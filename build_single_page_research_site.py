from __future__ import annotations

import html
import json
import re
from datetime import datetime
from pathlib import Path

from build_research_site import IMAGE_SOURCE, OUTPUTS, DEST, SITE_TITLE, cap, prepare, prepare_dashboard_companies

TARGET_HTML = "2026 H2 吴梓豪A股公司追踪 2026.7.html"
MARKET_DATA = DEST / "market-data.json"
WEEKLY_OBSERVATIONS = DEST / "weekly-observations.json"
RATINGS_2027Q1 = DEST / "ratings-2027q1.json"
RATINGS_MARKET_DATA = DEST / "ratings-market-data.json"


def load_ratings_2027q1() -> dict | None:
    if not RATINGS_2027Q1.exists():
        return None
    return json.loads(RATINGS_2027Q1.read_text(encoding="utf-8"))


def apply_ratings_market_data(records: list[dict], report_date: str = "2026-12-25") -> tuple[str, str, str]:
    """Overlay latest closing quotes onto 2027Q1 records and recalculate forward PE & upside space."""
    for r in records:
        r["ref_price"] = r["price"]
        r["ref_market_cap_yi"] = r["market_cap_yi"]
        r["quote_time"] = f"{report_date} 15:00:00"
        r["change_from_ref_pct"] = 0.0

    if not RATINGS_MARKET_DATA.exists():
        day = report_date[5:].replace("-", "/") if len(report_date) >= 10 else "12/25"
        return report_date, day, f"基准日：{report_date}（待接入实时收盘行情）"

    mdata = json.loads(RATINGS_MARKET_DATA.read_text(encoding="utf-8"))
    quotes = mdata.get("quotes", {})
    q_iso = mdata.get("quote_date") or report_date
    q_day = q_iso[5:].replace("-", "/") if len(q_iso) >= 10 else "最新"

    for r in records:
        sym = r.get("symbol")
        q = quotes.get(sym) if sym else None
        if not q:
            continue
        live_price = float(q["price"])
        live_cap = float(q["market_cap_yi"])
        ref_price = float(r["ref_price"] or 0)
        r["price"] = live_price
        r["market_cap_yi"] = live_cap
        r["quote_time"] = q.get("quote_time") or r["quote_time"]
        r["fallback"] = bool(q.get("fallback", False))
        r["change_from_ref_pct"] = (
            round((live_price - ref_price) / ref_price * 100, 1) if ref_price > 0 else 0.0
        )

        # Recalculate 26/27 forward PE using live market cap (matching Excel =E/F, =E/G)
        p26 = r.get("profit_26_yi")
        p27 = r.get("profit_27_yi")
        if isinstance(p26, (int, float)) and p26 > 0 and r.get("pe_26") != "NA":
            r["pe_26"] = round(live_cap / p26)
        if isinstance(p27, (int, float)) and p27 > 0 and r.get("pe_27") != "NA":
            r["pe_27"] = round(live_cap / p27)

        # Recalculate 27Q1 space using live market cap (matching Excel =(M-E)/E)
        target_cap = r.get("target_cap_27q1_yi")
        if isinstance(target_cap, (int, float)) and live_cap > 0:
            r["space_27q1_pct"] = round((target_cap - live_cap) / live_cap * 100, 1)

    updated_at = mdata.get("updated_at") or q_iso
    live_cnt = mdata.get("live_count", len(quotes))
    total_cnt = mdata.get("count", len(records))
    hk_note = "A 股 + 港股均已锁定收盘" if mdata.get("hk_settled") else "A 股已锁定 15:00 收盘，港股将于 16:00 收盘后自动补录"
    meta = f"收盘行情日：{q_iso}（更新时间 {updated_at} · 实时 {live_cnt}/{total_cnt} 家 · {hk_note}）"
    return q_iso, q_day, meta


def fmt_metric(val: object, suffix: str = "") -> str:
    if val is None or val == "" or val == "NA":
        return "—"
    if isinstance(val, (int, float)):
        if float(val).is_integer():
            return f"{int(val):,}{suffix}"
        return f"{val:,.1f}{suffix}"
    return f"{val}{suffix}"


def fmt_price_1dp(val: object, suffix: str = "") -> str:
    if val is None or val == "" or val == "NA":
        return "—"
    if isinstance(val, (int, float)):
        return f"{float(val):,.1f}{suffix}"
    return f"{val}{suffix}"


def fmt_int(val: object, suffix: str = "") -> str:
    if val is None or val == "" or val == "NA":
        return "—"
    if isinstance(val, (int, float)):
        return f"{round(float(val)):,}{suffix}"
    return f"{val}{suffix}"


def fmt_score_delta(score: float, prev: float | None) -> str:
    if prev is None:
        return '<span class="delta-new">NEW</span>'
    diff = round(score - prev, 1)
    if diff > 0:
        return f'<span class="delta-up">+{diff:.1f}</span>'
    if diff < 0:
        return f'<span class="delta-down">{diff:.1f}</span>'
    return '<span class="delta-flat">0.0</span>'


def trim_repeated_company_heading(companies: list[dict]) -> None:
    for company in companies:
        escaped_name = re.escape(html.escape(company["name"]))
        company["content"] = re.sub(
            rf"<h2>\s*{escaped_name}\s*(.*?)</h2>",
            lambda match: f"<h2>{match.group(1).strip()}</h2>" if match.group(1).strip() else "",
            company["content"],
            count=1,
        )


def pct(value: float) -> str:
    return f"{value:+.1f}%"


def price(value: float | str) -> str:
    return f"{float(value):.1f}"


def pct_number(value: object) -> float | None:
    if value is None:
        return None
    text = str(value).strip().replace("%", "").replace("+", "").replace(",", "")
    if text in {"", "-", "—"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def annotate_dashboard_ranks(companies: list[dict]) -> None:
    for company in companies:
        company.pop("drawdown_rank", None)
        company.pop("upside_rank", None)

    drawdowns = [(pct_number(company.get("drawdown_from_recent_high")), company) for company in companies]
    drawdowns = [(value, company) for value, company in drawdowns if value is not None and value < 0]
    for rank, (_value, company) in enumerate(sorted(drawdowns, key=lambda item: item[0])[:3], start=1):
        company["drawdown_rank"] = rank

    upsides = [(pct_number(company.get("space")), company) for company in companies]
    upsides = [(value, company) for value, company in upsides if value is not None and value > 0]
    for rank, (_value, company) in enumerate(sorted(upsides, key=lambda item: item[0], reverse=True)[:3], start=1):
        company["upside_rank"] = rank


def ranked_metric(value: object, kind: str, rank: object | None) -> str:
    text = html.escape(str(value))
    if rank in {1, 2, 3}:
        return f'<span class="rank-badge rank-{kind}-{rank}">{text}</span>'
    return f'<span class="num-plain">{text}</span>'


def format_source_note(value: object, recommendation_score: object) -> str:
    """Render the recommendation score and date-tagged historical research excerpts (newest first)."""
    note = html.escape(str(value)).strip()
    label_map = {
        "一更：": '<span class="ver-tag">07.17 一更</span>',
        "二更：": '<span class="ver-tag">08 月二更</span>',
        "三更：": '<span class="ver-tag">09.07 三更</span>',
        "四更：": '<span class="ver-tag">11.01 四更</span>',
        "五更：": '<span class="ver-tag ver-latest">12.25 五更</span>',
    }
    marker_pat = r"(一更：|二更：|三更：|四更：|五更：)"
    if not re.search(marker_pat, note):
        updates = f'<div class="excerpt-line"><span class="ver-tag ver-latest">12.25 摘录</span>{note}</div>'
    else:
        parts = re.split(marker_pat, note)
        lines = []
        if parts[0].strip():
            lines.append(f'<div class="excerpt-line"><span class="ver-tag">08 月摘录</span>{parts[0].strip()}</div>')
        for idx in range(1, len(parts), 2):
            marker = parts[idx]
            body = parts[idx + 1].strip() if idx + 1 < len(parts) else ""
            if body:
                lines.append(f'<div class="excerpt-line">{label_map[marker]}{body}</div>')
        lines.reverse()
        updates = "".join(lines)
    return (
        f'<div class="excerpt-head"><strong>27Q1 推荐指数 {float(recommendation_score):.1f}</strong>'
        f'<span class="excerpt-date-chip">截至 2026-12-25 · 新观点置顶</span></div>{updates}'
    )


def summarize_validation(market_data: dict) -> str:
    """按每只标的的校验字段汇总，避免对 validation 固定前缀误匹配。"""
    quotes = list((market_data.get("quotes") or {}).values())
    if not quotes:
        return "无行情数据"
    em = [q.get("eastmoney_check") for q in quotes]
    sina = [q.get("sina_check") for q in quotes]
    if "review" in em or "review" in sina:
        return "双源差异需复核"
    missing = sum(1 for value in em if value != "pass")
    if missing == len(quotes):
        return "东方财富暂未返回，已保留主源数据"
    if missing:
        return f"双源校验通过（{missing} 家东方财富未返回）"
    return "双源校验通过"


def quote_date_iso(companies: list[dict]) -> str:
    for company in companies:
        quote_time = company.get("quote_time")
        if quote_time and len(quote_time) >= 10:
            return quote_time[:10]
    return ""


def quote_day_label(companies: list[dict]) -> str:
    for company in companies:
        quote_time = company.get("quote_time")
        if not quote_time:
            continue
        try:
            dt = datetime.strptime(quote_time[:19], "%Y-%m-%d %H:%M:%S")
            return f"{dt.month:02d}/{dt.day:02d}"
        except ValueError:
            continue
    return "当前"


def inject_chapter_anchors(company_id: str, content_html: str) -> tuple[str, list[tuple[str, str]]]:
    """Add stable anchor ids to chapter <h3> headings and return TOC items."""
    chapters: list[tuple[str, str]] = []

    def _repl(match: re.Match[str]) -> str:
        inner = match.group(1).strip()
        plain = re.sub(r"<[^>]+>", "", inner).strip()
        if not plain:
            return match.group(0)
        idx = len(chapters) + 1
        anchor = f"{company_id}-sec-{idx}"
        short = re.sub(r"^第[一二三四五六七八九十]+章[：:\s]*", "", plain).strip() or plain
        label = f"{idx}. {short}"
        chapters.append((anchor, label))
        return f'<h3 id="{anchor}" class="chapter-heading">{inner}</h3>'

    updated = re.sub(r"<h3>(第[一二三四五六七八九十]+章.*?)</h3>", _repl, content_html)
    return updated, chapters


def dashboard_company_cell(company: dict) -> str:
    name = html.escape(str(company["name"]))
    code = html.escape(str(company["code"]))
    if company.get("content"):
        return f'<a class="company-link" href="#{company["id"]}" data-target="{company["id"]}">{name}</a><span class="ticker-mono">{code}</span>'
    return f'<strong class="company-link">{name}</strong><span class="ticker-mono">{code}</span>'


def apply_market_data(companies: list[dict]) -> dict | None:
    if not MARKET_DATA.exists():
        return None
    data = json.loads(MARKET_DATA.read_text(encoding="utf-8"))
    quotes = data.get("quotes", {})
    for company in companies:
        code = str(company["code"]).split(".")[0].strip()
        quote = quotes.get(code)
        if not quote:
            continue
        current_cap = float(quote["market_cap_yi"])
        company["current_market_cap"] = current_cap
        company["current_price"] = float(quote["price"])
        company["change_from_start"] = pct((current_cap - float(company["start_market_cap"])) / float(company["start_market_cap"]) * 100)
        company["space"] = pct((float(company["year_end_market_cap"]) - current_cap) / current_cap * 100)
        if quote.get("drawdown_from_recent_high_pct") is not None:
            company["drawdown_from_recent_high"] = pct(float(quote["drawdown_from_recent_high_pct"]))
        company["quote_time"] = quote.get("quote_time", "")
    return data


def base_css() -> str:
    return """
:root {
  --pw-canvas: #fbfaf7;
  --pw-paper: #fffdf8;
  --pw-paper-2: #f5f1ea;
  --pw-paper-2-glass: rgba(245, 241, 234, 0.78);
  --pw-line: #e9e2d8;
  --pw-line-strong: #d7cdc0;
  --pw-ink: #17141d;
  --pw-ink-soft: #34303d;
  --pw-muted: #686472;
  --pw-info: #8a8492;
  --pw-violet: #7257e8;
  --pw-violet-hover: #6245d7;
  --pw-violet-soft: #f0ecff;
  --pw-violet-border: rgba(114, 87, 232, 0.28);
  --pw-violet-bg-tint: rgba(114, 87, 232, 0.055);
  --pw-highlight: #fef08a;
  --pw-baseline: #f7f3ec;
  --pw-shadow-xs: 0 1px 2px rgba(23, 20, 29, 0.05);
  --pw-shadow-sm: 0 1px 3px rgba(23, 20, 29, 0.08), 0 1px 2px -1px rgba(23, 20, 29, 0.06);
  --pw-shadow-pop: 0 14px 40px rgba(23, 20, 29, 0.14);
  --pw-font-sans: "Inter", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", ui-sans-serif, system-ui, sans-serif;
  --pw-font-serif: "DM Serif Display", Georgia, "Songti SC", serif;
  --pw-font-mono: "Roboto Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
html.dark {
  --pw-canvas: #121019;
  --pw-paper: #1b1724;
  --pw-paper-2: #241f2e;
  --pw-paper-2-glass: rgba(27, 23, 36, 0.82);
  --pw-line: #302a3d;
  --pw-line-strong: #433b54;
  --pw-ink: #fbfaf7;
  --pw-ink-soft: #dcd6e6;
  --pw-muted: #b8b1c4;
  --pw-info: #8f879c;
  --pw-violet: #a995ff;
  --pw-violet-hover: #c0b1ff;
  --pw-violet-soft: rgba(169, 149, 255, 0.16);
  --pw-violet-border: rgba(169, 149, 255, 0.34);
  --pw-violet-bg-tint: rgba(169, 149, 255, 0.08);
  --pw-baseline: #201b2a;
  --pw-shadow-xs: 0 1px 2px rgba(0, 0, 0, 0.25);
  --pw-shadow-sm: 0 2px 6px rgba(0, 0, 0, 0.32);
  --pw-shadow-pop: 0 18px 50px rgba(0, 0, 0, 0.55);
}
* { box-sizing: border-box; }
html, body { min-height: 100%; }
body {
  margin: 0;
  font-family: var(--pw-font-sans);
  font-size: 14px;
  line-height: 1.55;
  background: var(--pw-canvas);
  color: var(--pw-ink);
  -webkit-font-smoothing: antialiased;
}
a { color: inherit; text-decoration: none; }
button, input { font-family: inherit; }

/* App Shell: Podwise warm stone left rail + cream canvas */
.app {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 236px minmax(0, 1fr);
}
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  padding: 14px 12px 12px;
  background: var(--pw-paper-2);
  border-right: 1px solid var(--pw-line);
  overflow: hidden;
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 8px 12px;
}
.brand-mark {
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  border-radius: 7px;
  background: var(--pw-violet);
  color: #fbfaf7;
  display: grid;
  place-items: center;
  box-shadow: var(--pw-shadow-xs);
}
.brand-text { min-width: 0; }
.brand-text strong {
  display: block;
  font-size: 14px;
  font-weight: 700;
  color: var(--pw-ink);
  letter-spacing: -0.01em;
  line-height: 1.25;
}
.brand-text span {
  display: block;
  font-size: 11px;
  color: var(--pw-info);
  line-height: 1.3;
  margin-top: 1px;
}
.nav-group { display: grid; gap: 2px; }
.nav-divider { height: 1px; background: var(--pw-line); margin: 10px 6px; }
.nav-section-label {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 10px 6px;
  font-size: 11px;
  font-weight: 600;
  color: var(--pw-info);
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.nav-scroll {
  flex: 1 1 auto;
  overflow-y: auto;
  padding-right: 2px;
  display: grid;
  align-content: start;
  gap: 2px;
  scrollbar-width: thin;
}
.nav-main, .nav-company {
  display: flex;
  align-items: center;
  gap: 9px;
  min-height: 35px;
  padding: 6px 10px;
  border-radius: 5px;
  color: var(--pw-muted);
  font-size: 13px;
  font-weight: 500;
  transition: background .12s ease, color .12s ease;
}
.nav-main:hover, .nav-company:hover {
  background: var(--pw-paper);
  color: var(--pw-ink);
}
.nav-main.active, .nav-company.active {
  background: var(--pw-paper);
  color: var(--pw-ink);
  font-weight: 600;
  box-shadow: var(--pw-shadow-xs);
}
.nav-main svg { width: 15px; height: 15px; flex: 0 0 15px; opacity: .78; }
.nav-main.active svg { color: var(--pw-violet); opacity: 1; }
.nav-badge {
  margin-left: auto;
  padding: 1px 6px;
  border-radius: 999px;
  background: var(--pw-violet-soft);
  color: var(--pw-violet);
  font-family: var(--pw-font-mono);
  font-size: 10px;
  font-weight: 600;
}
.nav-company { justify-content: space-between; gap: 6px; }
.nav-company-left { display: flex; align-items: center; gap: 7px; min-width: 0; }
.nav-dot {
  width: 5px;
  height: 5px;
  border-radius: 999px;
  background: var(--pw-line-strong);
  flex: 0 0 5px;
}
.nav-company.active .nav-dot { background: var(--pw-violet); }
.nav-company-name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.nav-company-space {
  font-family: var(--pw-font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 11px;
  color: var(--pw-info);
  flex: 0 0 auto;
}
.sidebar-foot {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--pw-line);
  display: grid;
  gap: 8px;
}
.status-card {
  padding: 9px 10px;
  border-radius: 6px;
  border: 1px solid var(--pw-violet-border);
  background: var(--pw-violet-bg-tint);
  display: grid;
  gap: 3px;
}
.status-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  font-size: 11px;
  font-weight: 600;
  color: var(--pw-violet);
}
.status-pill {
  padding: 1px 6px;
  border-radius: 999px;
  background: var(--pw-violet);
  color: #fbfaf7;
  font-size: 10px;
  font-weight: 600;
  line-height: 1.4;
}
.status-card small {
  font-size: 11px;
  color: var(--pw-muted);
  font-family: var(--pw-font-mono);
}

/* Podwise 3-way segmented theme toggle */
.theme-switch {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 2px;
  padding: 3px;
  border-radius: 6px;
  background: rgba(233, 226, 216, 0.65);
}
html.dark .theme-switch { background: rgba(48, 42, 61, 0.7); }
.theme-btn {
  height: 28px;
  border: 0;
  border-radius: 4px;
  background: transparent;
  color: var(--pw-muted);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: background .12s ease, color .12s ease;
}
.theme-btn:hover { color: var(--pw-ink); }
.theme-btn.active {
  background: var(--pw-paper);
  color: var(--pw-ink);
  font-weight: 600;
  box-shadow: var(--pw-shadow-xs);
}

/* Main Column & Translucent Topbar */
.main-col { min-width: 0; display: flex; flex-direction: column; }
.topbar {
  position: sticky;
  top: 0;
  z-index: 6;
  height: 48px;
  padding: 0 28px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  background: var(--pw-paper-2-glass);
  backdrop-filter: blur(16px) saturate(150%);
  -webkit-backdrop-filter: blur(16px) saturate(150%);
  border-bottom: 1px solid var(--pw-line);
}
.topbar-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
.circle-back {
  width: 30px;
  height: 30px;
  border-radius: 999px;
  border: 1px solid var(--pw-line);
  background: var(--pw-paper);
  color: var(--pw-ink);
  display: inline-grid;
  place-items: center;
  cursor: pointer;
  box-shadow: var(--pw-shadow-xs);
  transition: background .12s ease, border-color .12s ease;
}
.circle-back:hover { background: var(--pw-paper-2); border-color: var(--pw-line-strong); }
.circle-back[hidden] { display: none; }
.topbar-crumb {
  font-size: 13px;
  font-weight: 600;
  color: var(--pw-ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.topbar-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--pw-muted);
  white-space: nowrap;
}
.topbar-pill {
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--pw-paper);
  border: 1px solid var(--pw-line);
  font-family: var(--pw-font-mono);
  font-size: 11px;
  color: var(--pw-ink-soft);
}
.content {
  min-width: 0;
  width: 100%;
  max-width: 1280px;
  margin: 0 auto;
  padding: 24px 28px 64px;
}
.view { display: none; scroll-margin-top: 72px; }
.view.active { display: block; }

/* Typography & Editorial Cards */
.eyebrow {
  margin: 0 0 6px;
  font-family: var(--pw-font-mono);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--pw-violet);
}
h1 {
  margin: 0;
  font-size: 24px;
  font-weight: 700;
  line-height: 1.25;
  letter-spacing: -0.02em;
  color: var(--pw-ink);
}
h2 {
  margin: 0;
  font-size: 19px;
  font-weight: 600;
  line-height: 1.35;
  letter-spacing: -0.01em;
  color: var(--pw-ink);
}
.lead { margin: 8px 0 0; color: var(--pw-muted); font-size: 14px; line-height: 1.7; }
.paper-card {
  background: var(--pw-paper);
  border: 1px solid var(--pw-line);
  border-radius: 10px;
  box-shadow: var(--pw-shadow-xs);
  padding: 22px 24px;
}
.paper-card + .paper-card { margin-top: 18px; }
.stale-warning { color: #d92d20; font-weight: 600; margin-left: 6px; }
html.dark .stale-warning { color: #ff857a; }

/* Home View */
.hero-card {
  background: var(--pw-paper);
  border: 1px solid var(--pw-line);
  border-radius: 12px;
  box-shadow: var(--pw-shadow-sm);
  padding: 26px 28px;
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(260px, 0.75fr);
  gap: 24px;
  align-items: center;
}
.hero-title { font-size: 28px; line-height: 1.22; }
.hero-actions { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; }
.btn-ink {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 38px;
  padding: 0 16px;
  border-radius: 6px;
  border: 0;
  background: var(--pw-ink);
  color: var(--pw-canvas);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: opacity .12s ease;
}
.btn-ink:hover { opacity: 0.88; }
.btn-soft {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 38px;
  padding: 0 14px;
  border-radius: 6px;
  border: 1px solid var(--pw-line);
  background: var(--pw-paper-2);
  color: var(--pw-ink);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: background .12s ease, border-color .12s ease;
}
.btn-soft:hover { background: var(--pw-line); }
.hero-metrics { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.metric-tile {
  padding: 13px 14px;
  border: 1px solid var(--pw-line);
  border-radius: 8px;
  background: var(--pw-canvas);
}
.metric-tile span { display: block; font-size: 11px; color: var(--pw-info); margin-bottom: 4px; }
.metric-tile strong {
  font-size: 17px;
  font-weight: 700;
  color: var(--pw-ink);
  font-variant-numeric: tabular-nums;
}
.prose-block p { margin: 10px 0 0; color: var(--pw-ink-soft); line-height: 1.8; font-size: 14px; }
.company-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin-top: 16px;
}
.company-card {
  display: grid;
  gap: 8px;
  padding: 15px 16px;
  border-radius: 8px;
  border: 1px solid var(--pw-line);
  background: var(--pw-paper);
  box-shadow: var(--pw-shadow-xs);
  transition: background .12s ease, border-color .12s ease, transform .12s ease;
}
.company-card:hover {
  background: var(--pw-paper-2);
  border-color: var(--pw-violet-border);
  transform: translateY(-1px);
}
.company-card-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.ticker-pill {
  font-family: var(--pw-font-mono);
  font-size: 11px;
  font-weight: 500;
  color: var(--pw-violet);
  background: var(--pw-violet-soft);
  padding: 2px 7px;
  border-radius: 4px;
}
.company-card strong { font-size: 16px; font-weight: 600; color: var(--pw-ink); }
.company-card .card-track { font-size: 12px; color: var(--pw-muted); }
.company-card-foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 8px;
  border-top: 1px solid var(--pw-line);
  font-size: 12px;
  font-family: var(--pw-font-mono);
  font-variant-numeric: tabular-nums;
  color: var(--pw-ink-soft);
}

/* Dashboard Summary Strip */
.dash-head { margin-bottom: 16px; }
.dash-meta-line {
  margin: 8px 0 0;
  font-size: 12px;
  color: var(--pw-muted);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}
.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 18px;
}
.summary-tile {
  padding: 14px 16px;
  background: var(--pw-paper);
  border: 1px solid var(--pw-line);
  border-radius: 8px;
  box-shadow: var(--pw-shadow-xs);
}
.summary-tile span { display: block; font-size: 12px; color: var(--pw-info); margin-bottom: 6px; }
.summary-tile strong {
  display: block;
  font-size: 20px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  color: var(--pw-ink);
  line-height: 1.2;
}
.summary-tile small { display: block; margin-top: 4px; font-size: 12px; color: var(--pw-muted); }

/* Podwise Search Bar & Underline Tabs */
.search-row {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
}
.search-input-wrap { position: relative; flex: 1 1 auto; }
.search-icon {
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  width: 15px;
  height: 15px;
  color: var(--pw-info);
  pointer-events: none;
}
.dashboard-search {
  width: 100%;
  height: 40px;
  padding: 0 12px 0 36px;
  border: 1px solid var(--pw-line);
  border-radius: 6px;
  background: var(--pw-paper);
  color: var(--pw-ink);
  font-size: 14px;
  box-shadow: var(--pw-shadow-xs);
  transition: border-color .12s ease, box-shadow .12s ease;
}
.dashboard-search::placeholder { color: var(--pw-info); }
.dashboard-search:focus {
  outline: none;
  border-color: var(--pw-violet);
  box-shadow: 0 0 0 3px rgba(114, 87, 232, 0.16);
}
.search-reset { height: 40px; padding: 0 16px; }

.tabs-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px;
  border-bottom: 1px solid var(--pw-line);
  margin-bottom: 14px;
}
.pw-tabs { display: flex; gap: 22px; }
.pw-tab {
  position: relative;
  padding: 8px 2px 10px;
  border: 0;
  border-bottom: 2px solid transparent;
  background: transparent;
  color: var(--pw-muted);
  font-size: 15px;
  font-weight: 400;
  cursor: pointer;
  margin-bottom: -1px;
  transition: color .12s ease;
}
.pw-tab:hover { color: var(--pw-ink); }
.pw-tab.active {
  color: var(--pw-ink);
  font-weight: 600;
  border-bottom-color: var(--pw-ink);
}
.sort-group {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
  padding-bottom: 8px;
}
.sort-label { color: var(--pw-info); font-size: 12px; margin-right: 2px; }
.sort-btn {
  height: 29px;
  padding: 0 10px;
  border: 1px solid var(--pw-line);
  border-radius: 6px;
  background: var(--pw-paper);
  color: var(--pw-muted);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: background .12s ease, color .12s ease, border-color .12s ease;
}
.sort-btn:hover { background: var(--pw-paper-2); color: var(--pw-ink); }
.sort-btn.active {
  background: var(--pw-ink);
  border-color: var(--pw-ink);
  color: var(--pw-canvas);
  font-weight: 600;
}

/* Dashboard Clean Zero-Overflow Table */
.panel-hidden { display: none !important; }
.table-caption { font-size: 12px; color: var(--pw-info); margin: 0 0 8px; }
.table-wrap {
  width: 100%;
  overflow-x: auto;
  background: var(--pw-paper);
  border: 1px solid var(--pw-line);
  border-radius: 8px;
  box-shadow: var(--pw-shadow-xs);
}
#dashboardTable, #ratingsTable {
  width: 100%;
  min-width: 960px;
  border-collapse: collapse;
  background: var(--pw-paper);
}
#ratingsTable {
  min-width: 900px;
  border-collapse: separate;
  border-spacing: 0;
}
#ratingsTableWrap { overflow: visible; }
#dashboardTable th, #dashboardTable td, #ratingsTable th, #ratingsTable td {
  padding: 11px 10px;
  border-bottom: 1px solid var(--pw-line);
  font-size: 13px;
  line-height: 1.45;
  vertical-align: middle;
}
#ratingsTable th, #ratingsTable td {
  padding: 10px 7px;
  font-size: 12.5px;
}
#dashboardTable tbody tr:last-child td, #ratingsTable tbody tr:last-child td { border-bottom: 0; }
#dashboardTable tbody tr, #ratingsTable tbody tr { transition: background .1s ease; }
#dashboardTable tbody tr:hover td, #ratingsTable tbody tr:hover td { background: var(--pw-paper-2); }
#dashboardTable th, #ratingsTable th {
  background: var(--pw-paper-2);
  color: var(--pw-muted);
  font-size: 12px;
  font-weight: 600;
  text-align: left;
  white-space: nowrap;
}
#ratingsTable thead th {
  position: sticky;
  top: 48px;
  z-index: 4;
  background: var(--pw-paper-2);
  box-shadow: inset 0 -1px 0 var(--pw-line-strong), 0 2px 6px rgba(23, 20, 29, 0.05);
}
html.dark #ratingsTable thead th {
  box-shadow: inset 0 -1px 0 var(--pw-line-strong), 0 2px 8px rgba(0, 0, 0, 0.28);
}
#ratingsTable thead th:first-child { border-top-left-radius: 7px; }
#ratingsTable thead th:last-child { border-top-right-radius: 7px; }
@media (max-width: 1199px) and (min-width: 861px) {
  #ratingsTableWrap {
    overflow: auto;
    max-height: calc(100vh - 96px);
  }
  #ratingsTable thead th { top: 0; }
}
#dashboardTable th.metric-cell, #dashboardTable td.metric-cell,
#ratingsTable th.metric-cell, #ratingsTable td.metric-cell {
  text-align: right;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
#dashboardTable th.baseline, #dashboardTable td.baseline {
  background: var(--pw-baseline);
  color: var(--pw-muted);
}
#dashboardTable tbody tr:hover td.baseline { background: var(--pw-paper-2); }
#dashboardTable th:first-child, #dashboardTable td:first-child,
#ratingsTable th:first-child, #ratingsTable td:first-child {
  position: sticky;
  left: 0;
  z-index: 1;
  background: var(--pw-paper);
  box-shadow: 1px 0 0 var(--pw-line);
  min-width: 126px;
}
#dashboardTable th:first-child, #ratingsTable th:first-child { background: var(--pw-paper-2); z-index: 2; }
#dashboardTable tbody tr:hover td:first-child, #ratingsTable tbody tr:hover td:first-child { background: var(--pw-paper-2); }
.filter-bar { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; align-items: center; }
.filter-chip {
  height: 28px;
  padding: 0 10px;
  border-radius: 999px;
  border: 1px solid var(--pw-line);
  background: var(--pw-paper);
  color: var(--pw-muted);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
  transition: background .12s ease, color .12s ease, border-color .12s ease;
}
.filter-chip:hover { background: var(--pw-paper-2); color: var(--pw-ink); }
.filter-chip.active { background: var(--pw-violet); border-color: var(--pw-violet); color: #fbfaf7; font-weight: 600; }
.tier-chip.active { background: var(--pw-ink); border-color: var(--pw-ink); color: var(--pw-canvas); }
.ratings-count-bar { font-size: 12px; color: var(--pw-muted); margin: 0 0 8px; display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
.core-badge {
  display: inline-block;
  margin-left: 5px;
  padding: 1px 5px;
  border-radius: 4px;
  background: var(--pw-violet-soft);
  color: var(--pw-violet);
  font-size: 10px;
  font-weight: 600;
  vertical-align: middle;
}
.delta-up { font-family: var(--pw-font-mono); font-size: 11px; color: #166534; margin-left: 4px; }
.delta-down { font-family: var(--pw-font-mono); font-size: 11px; color: #912018; margin-left: 4px; }
.delta-flat { font-family: var(--pw-font-mono); font-size: 11px; color: var(--pw-info); margin-left: 4px; }
.delta-new { font-family: var(--pw-font-mono); font-size: 10px; padding: 1px 4px; border-radius: 4px; background: var(--pw-violet); color: #fbfaf7; margin-left: 4px; }
html.dark .delta-up { color: #86efac; }
html.dark .delta-down { color: #fda29b; }
.space-pos { font-family: var(--pw-font-mono); color: #166534; font-weight: 600; }
.space-neg { font-family: var(--pw-font-mono); color: #912018; }
html.dark .space-pos { color: #86efac; }
html.dark .space-neg { color: #fda29b; }
.score-high { background: #dcfce7; color: #166534; }
.score-low { background: #fee4e2; color: #912018; }
html.dark .score-high { background: rgba(34, 197, 94, 0.22); color: #86efac; }
html.dark .score-low { background: rgba(240, 68, 56, 0.22); color: #fda29b; }
th.sortable { cursor: pointer; user-select: none; }
th.sortable:hover { color: var(--pw-ink); }
.company-link {
  display: block;
  font-size: 14px;
  font-weight: 600;
  color: var(--pw-ink);
  margin-bottom: 2px;
}
.company-link:hover { color: var(--pw-violet); }
.ticker-mono {
  display: block;
  font-family: var(--pw-font-mono);
  font-size: 11px;
  color: var(--pw-info);
}
.track-cell { color: var(--pw-muted); font-size: 12px; max-width: 150px; }
.num-strong { font-weight: 600; color: var(--pw-ink); font-family: var(--pw-font-mono); }
.num-plain { font-family: var(--pw-font-mono); color: var(--pw-ink-soft); }
.score-pill {
  display: inline-block;
  padding: 2px 7px;
  border-radius: 999px;
  background: var(--pw-violet-soft);
  color: var(--pw-violet);
  font-family: var(--pw-font-mono);
  font-size: 12px;
  font-weight: 600;
}
.excerpt-trigger {
  height: 28px;
  padding: 0 10px;
  border: 1px solid var(--pw-line);
  border-radius: 6px;
  background: var(--pw-paper-2);
  color: var(--pw-ink);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
  transition: background .12s ease, border-color .12s ease, color .12s ease;
}
.excerpt-trigger:hover {
  border-color: var(--pw-violet);
  color: var(--pw-violet);
  background: var(--pw-violet-soft);
}

/* Rank Badges (refined editorial tones) */
.rank-badge {
  display: inline-block;
  min-width: 64px;
  padding: 3px 8px;
  border-radius: 5px;
  font-family: var(--pw-font-mono);
  font-size: 12px;
  font-weight: 600;
  text-align: center;
}
.rank-down-1 { background: #fee4e2; color: #912018; }
.rank-down-2 { background: #ffedd5; color: #9a3412; }
.rank-down-3 { background: #fef3c7; color: #854d0e; }
.rank-up-1 { background: #dcfce7; color: #166534; }
.rank-up-2 { background: #e8f8ee; color: #1f6b3b; }
.rank-up-3 { background: #f0f9e8; color: #3f6212; }
html.dark .rank-down-1 { background: rgba(240, 68, 56, 0.22); color: #fda29b; }
html.dark .rank-down-2 { background: rgba(247, 144, 9, 0.2); color: #fec84b; }
html.dark .rank-down-3 { background: rgba(234, 179, 8, 0.18); color: #fde047; }
html.dark .rank-up-1 { background: rgba(34, 197, 94, 0.22); color: #86efac; }
html.dark .rank-up-2 { background: rgba(34, 197, 94, 0.15); color: #a7f3d0; }
html.dark .rank-up-3 { background: rgba(132, 204, 22, 0.16); color: #d9f99d; }

/* Podwise-style 2-Column Editorial Excerpt Cards */
.excerpt-cards-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}
.e-card {
  padding: 16px 18px;
  border-radius: 8px;
  border: 1px solid var(--pw-line);
  background: var(--pw-paper);
  box-shadow: var(--pw-shadow-xs);
  display: grid;
  align-content: start;
  gap: 10px;
  transition: background .12s ease, border-color .12s ease;
}
.e-card:hover { background: var(--pw-paper-2); border-color: var(--pw-line-strong); }
.e-card-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }
.e-card-title { font-size: 16px; font-weight: 600; color: var(--pw-ink); }
.e-card-title:hover { color: var(--pw-violet); }
.e-card-sub { font-size: 12px; color: var(--pw-muted); margin-top: 2px; }
.e-card-kpis {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 6px;
  padding: 8px;
  border-radius: 6px;
  background: var(--pw-canvas);
  border: 1px solid var(--pw-line);
}
.e-kpi span { display: block; font-size: 11px; color: var(--pw-info); }
.e-kpi strong { font-size: 13px; font-family: var(--pw-font-mono); font-variant-numeric: tabular-nums; color: var(--pw-ink); }
.excerpt-head { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-bottom: 4px; }
.excerpt-head strong { color: var(--pw-ink); font-size: 12px; }
.excerpt-date-chip {
  display: inline-block;
  padding: 1px 7px;
  border-radius: 999px;
  background: var(--pw-paper-2);
  border: 1px solid var(--pw-line);
  color: var(--pw-muted);
  font-size: 11px;
  font-weight: 500;
}
.excerpt-line { margin-top: 6px; font-size: 13px; color: var(--pw-ink-soft); line-height: 1.65; }
.ver-tag {
  display: inline-block;
  margin-right: 6px;
  padding: 1px 6px;
  border-radius: 4px;
  background: var(--pw-paper-2);
  color: var(--pw-muted);
  font-family: var(--pw-font-mono);
  font-size: 11px;
  font-weight: 600;
}
.ver-tag.ver-latest { background: var(--pw-violet-soft); color: var(--pw-violet); }
.note { color: var(--pw-info); font-size: 12px; line-height: 1.7; margin: 14px 0 0; }

/* Slide-Over Excerpt Drawer */
.drawer-backdrop {
  position: fixed;
  inset: 0;
  z-index: 30;
  background: rgba(23, 20, 29, 0.35);
  backdrop-filter: blur(2px);
}
.drawer-backdrop[hidden] { display: none; }
.drawer {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  z-index: 31;
  width: min(480px, 94vw);
  background: var(--pw-paper);
  border-left: 1px solid var(--pw-line);
  box-shadow: var(--pw-shadow-pop);
  display: flex;
  flex-direction: column;
  padding: 20px 22px;
  overflow-y: auto;
}
.drawer[hidden] { display: none; }
.drawer-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--pw-line);
  margin-bottom: 16px;
}
.drawer-close {
  width: 30px;
  height: 30px;
  border-radius: 999px;
  border: 1px solid var(--pw-line);
  background: var(--pw-paper-2);
  color: var(--pw-ink);
  font-size: 16px;
  cursor: pointer;
}
.drawer-kpis {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 16px;
}
.drawer-kpi {
  padding: 10px;
  border-radius: 6px;
  background: var(--pw-canvas);
  border: 1px solid var(--pw-line);
}
.drawer-kpi span { display: block; font-size: 11px; color: var(--pw-info); margin-bottom: 3px; }
.drawer-kpi strong { font-size: 14px; font-family: var(--pw-font-mono); color: var(--pw-ink); }
.drawer-body { flex: 1 1 auto; }
.drawer-foot { margin-top: 18px; padding-top: 14px; border-top: 1px solid var(--pw-line); }

/* Company Research Article View */
.research-article {
  max-width: 900px;
  margin: 0 auto;
  background: var(--pw-paper);
  border: 1px solid var(--pw-line);
  border-radius: 10px;
  box-shadow: var(--pw-shadow-xs);
  padding: 28px 32px;
}
.article-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--pw-line);
  margin-bottom: 16px;
}
.quote-strip {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(112px, 1fr));
  gap: 8px;
  margin: 0 0 18px;
}
.quote-kpi {
  padding: 10px 12px;
  border-radius: 6px;
  background: var(--pw-canvas);
  border: 1px solid var(--pw-line);
}
.quote-kpi span { display: block; font-size: 11px; color: var(--pw-info); margin-bottom: 3px; }
.quote-kpi strong {
  font-size: 15px;
  font-family: var(--pw-font-mono);
  font-variant-numeric: tabular-nums;
  color: var(--pw-ink);
}
.chapter-toc {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 10px 12px;
  margin: 0 0 22px;
  border-radius: 8px;
  background: var(--pw-paper-2);
  border: 1px solid var(--pw-line);
}
.toc-chip {
  padding: 4px 10px;
  border-radius: 999px;
  background: var(--pw-paper);
  border: 1px solid var(--pw-line);
  color: var(--pw-muted);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: color .12s ease, border-color .12s ease;
}
.toc-chip:hover { color: var(--pw-violet); border-color: var(--pw-violet-border); }
.markdown-body { color: var(--pw-ink-soft); line-height: 1.85; font-size: 15px; }
.markdown-body h2 {
  margin: 30px 0 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--pw-line);
  font-size: 19px;
  scroll-margin-top: 64px;
}
.markdown-body h3 { margin: 26px 0 10px; padding-bottom: 6px; border-bottom: 1px solid var(--pw-line); font-size: 17px; color: var(--pw-ink); scroll-margin-top: 64px; }
.markdown-body h4 { margin: 18px 0 8px; font-size: 15px; color: var(--pw-ink); }
.markdown-body p { margin: 12px 0; }
.markdown-body blockquote {
  margin: 14px 0;
  padding: 12px 15px;
  border-left: 3px solid var(--pw-violet);
  border-radius: 0 6px 6px 0;
  background: var(--pw-paper-2);
  color: var(--pw-ink-soft);
}
.markdown-body pre {
  overflow-x: auto;
  padding: 14px 16px;
  border-radius: 8px;
  background: #17141d;
  color: #f5f1ea;
  font-family: var(--pw-font-mono);
  font-size: 13px;
  line-height: 1.65;
}
.markdown-body code { font-family: var(--pw-font-mono); font-size: .9em; }
.markdown-body :not(pre) > code {
  padding: 2px 5px;
  border-radius: 4px;
  background: var(--pw-paper-2);
  color: var(--pw-violet);
}
.markdown-body ul, .markdown-body ol { padding-left: 22px; }
.markdown-body .table-wrap { width: 100%; max-width: 100%; overflow-x: auto; margin: 14px 0; }
.markdown-body table { width: 100%; min-width: 0; border-collapse: collapse; background: var(--pw-paper); }
.markdown-body th, .markdown-body td {
  padding: 9px 11px;
  border-bottom: 1px solid var(--pw-line);
  font-size: 13px;
  line-height: 1.6;
  text-align: left;
  vertical-align: top;
}
.markdown-body th { background: var(--pw-paper-2); color: var(--pw-ink); font-weight: 600; }

/* Mobile Bar & Mobile Cards */
.mobile-bar {
  display: none;
  position: sticky;
  top: 0;
  z-index: 15;
  padding: 10px 14px;
  background: var(--pw-paper-2-glass);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border-bottom: 1px solid var(--pw-line);
}
.mobile-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.mobile-brand { display: flex; align-items: center; gap: 8px; min-width: 0; }
.mobile-brand strong { font-size: 15px; font-weight: 700; color: var(--pw-ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.mobile-top-actions { display: flex; align-items: center; gap: 6px; flex: 0 0 auto; }
.mobile-menu-button {
  height: 34px;
  padding: 0 11px;
  border-radius: 6px;
  border: 1px solid var(--pw-line);
  background: var(--pw-paper);
  color: var(--pw-ink);
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  flex: 0 0 auto;
}
.mobile-quick { display: flex; gap: 6px; padding-top: 8px; }
.mobile-chip {
  padding: 5px 12px;
  border-radius: 999px;
  border: 1px solid var(--pw-line);
  background: var(--pw-paper);
  color: var(--pw-muted);
  font-size: 12px;
  font-weight: 600;
}
.mobile-chip.active { background: var(--pw-ink); border-color: var(--pw-ink); color: var(--pw-canvas); }
.mobile-menu[hidden] { display: none; }
.mobile-menu {
  margin-top: 10px;
  max-height: calc(100vh - 130px);
  overflow: auto;
  padding: 12px;
  border-radius: 8px;
  border: 1px solid var(--pw-line);
  background: var(--pw-paper);
  box-shadow: var(--pw-shadow-pop);
}
.mobile-menu-title { margin: 0 0 8px; font-size: 11px; font-weight: 600; color: var(--pw-info); text-transform: uppercase; }
.mobile-menu-grid, .mobile-company-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; }
.mobile-menu-link {
  display: grid;
  gap: 2px;
  padding: 8px 10px;
  border-radius: 6px;
  border: 1px solid var(--pw-line);
  background: var(--pw-canvas);
  color: var(--pw-ink);
  font-size: 13px;
  font-weight: 600;
}
.mobile-menu-link small { font-size: 11px; font-weight: 400; color: var(--pw-muted); }
.mobile-menu-link.active { border-color: var(--pw-violet); background: var(--pw-violet-soft); color: var(--pw-violet); }
.mobile-cards { display: none; }
.m-card {
  padding: 14px;
  border: 1px solid var(--pw-line);
  border-radius: 8px;
  background: var(--pw-paper);
  box-shadow: var(--pw-shadow-xs);
  display: grid;
  gap: 10px;
}
.m-card-head { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
.m-card-head a { color: var(--pw-ink); font-size: 16px; font-weight: 700; }
.m-card-head small { color: var(--pw-info); font-family: var(--pw-font-mono); font-size: 11px; }
.m-card-track { color: var(--pw-muted); font-size: 12px; margin-top: -6px; }
.m-card-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; }
.m-kpi { padding: 7px 8px; border-radius: 6px; background: var(--pw-canvas); border: 1px solid var(--pw-line); }
.m-kpi span { display: block; color: var(--pw-info); font-size: 11px; margin-bottom: 2px; }
.m-kpi strong { font-size: 13px; font-family: var(--pw-font-mono); color: var(--pw-ink); }
.m-card details { border-top: 1px dashed var(--pw-line); padding-top: 8px; font-size: 12px; color: var(--pw-ink-soft); }
.m-card summary { cursor: pointer; color: var(--pw-violet); font-weight: 600; }
.back-to-top {
  position: fixed;
  right: 20px;
  bottom: 22px;
  z-index: 10;
  height: 36px;
  padding: 0 14px;
  border: 1px solid var(--pw-line);
  border-radius: 999px;
  background: var(--pw-ink);
  color: var(--pw-canvas);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  box-shadow: var(--pw-shadow-sm);
}
.back-to-top[hidden] { display: none; }

@media (max-width: 1120px) {
  .summary-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .hero-card { grid-template-columns: 1fr; }
  .company-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .excerpt-cards-grid { grid-template-columns: 1fr; }
}
@media (max-width: 860px) {
  .app { display: block; }
  .sidebar, .topbar { display: none; }
  .mobile-bar { display: block; }
  .content { padding: 16px 14px 48px; }
  .hero-card, .paper-card, .research-article { padding: 18px 16px; }
  .hero-title { font-size: 22px; }
  h1 { font-size: 21px; }
  .company-grid { grid-template-columns: 1fr; }
  .summary-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
  .summary-tile strong { font-size: 17px; }
  .tabs-toolbar { flex-direction: column; align-items: stretch; }
  #tablePanel, .table-caption, #cardsPanel, #ratingsTableWrap { display: none !important; }
  .mobile-cards { display: grid; gap: 12px; }
  .article-head { flex-direction: column; }
}
"""


def render(companies: list[dict], dashboard_companies: list[dict]) -> str:
    market_data = apply_market_data(dashboard_companies)
    annotate_dashboard_ranks(dashboard_companies)
    quote_day = quote_day_label(dashboard_companies)
    quote_iso = quote_date_iso(dashboard_companies) or "待更新"

    compact_validation = "待接入"
    market_note = "当前市值暂等于起点市值。接入行情快照后，这里会显示抓取时间、来源与校验结果。"
    if market_data:
        compact_validation = summarize_validation(market_data)
        market_note = (
            f'行情日：<strong id="quoteDate" data-quote-date="{html.escape(quote_iso)}">'
            f"{html.escape(quote_iso)}</strong> ｜ "
            f"快照生成：{html.escape(market_data.get('updated_at', ''))} ｜ "
            f"主源：腾讯行情 ｜ 校验：{html.escape(compact_validation)}"
            f'<span class="stale-warning" id="staleWarning" hidden></span>'
        )

    # Portfolio summary metrics
    changes = [pct_number(c.get("change_from_start")) for c in dashboard_companies]
    valid_changes = [v for v in changes if v is not None]
    avg_change = pct(sum(valid_changes) / len(valid_changes)) if valid_changes else "-"

    top_space_co = max(dashboard_companies, key=lambda c: pct_number(c.get("space")) or -999)
    top_score_co = max(dashboard_companies, key=lambda c: float(c.get("recommendation_score", 0)))

    home_icon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9.5"/></svg>'
    dash_icon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/></svg>'
    list_icon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/></svg>'
    brand_svg = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 17l5-5 4 3 7-8"/><path d="M16 7h4v4"/></svg>'

    ratings_data = load_ratings_2027q1() or {"edition": "2027Q1", "report_date": "2026-12-25", "records": []}
    ratings_records = ratings_data.get("records", [])
    ratings_count = len(ratings_records)

    nav_main = "\n".join(
        [
            f'<a class="nav-main" href="#home" data-target="home">{home_icon}<span>研究首页</span></a>',
            f'<a class="nav-main" href="#dashboard" data-target="dashboard">{dash_icon}<span>核心公司池</span><span class="nav-badge">{len(dashboard_companies)}</span></a>',
            f'<a class="nav-main" href="#ratings" data-target="ratings">{list_icon}<span>27Q1 全市场表</span><span class="nav-badge">{ratings_count}</span></a>',
        ]
    )
    nav_companies = "\n".join(
        f'<a href="#{c["id"]}" class="nav-company" data-target="{c["id"]}">'
        f'<span class="nav-company-left"><span class="nav-dot"></span><span class="nav-company-name">{html.escape(c["name"])}</span></span>'
        f'<span class="nav-company-space">{html.escape(c["space"])}</span></a>'
        for c in companies
    )
    mobile_main = "\n".join(
        [
            '<a class="mobile-chip" href="#home" data-target="home">首页</a>',
            '<a class="mobile-chip" href="#dashboard" data-target="dashboard">核心池</a>',
            f'<a class="mobile-chip" href="#ratings" data-target="ratings">27Q1 全表 ({ratings_count})</a>',
        ]
    )
    mobile_menu_main = "\n".join(
        [
            '<a class="mobile-menu-link" href="#home" data-target="home">研究首页</a>',
            '<a class="mobile-menu-link" href="#dashboard" data-target="dashboard">核心公司池</a>',
            f'<a class="mobile-menu-link" href="#ratings" data-target="ratings">2027Q1 全市场评分表<small>{ratings_count} 家 A+H 股</small></a>',
        ]
    )
    mobile_companies = "\n".join(
        f'<a class="mobile-menu-link" href="#{c["id"]}" data-target="{c["id"]}">{html.escape(c["name"])}<small>{html.escape(c["track"])}</small></a>'
        for c in companies
    )

    home_cards = "\n".join(
        f"""
        <a class="company-card" href="#{c['id']}" data-target="{c['id']}">
          <div class="company-card-top">
            <span class="ticker-pill">{html.escape(str(c['code']).split('/')[0].strip())}</span>
            <span class="score-pill">{float(c['recommendation_score']):.1f}</span>
          </div>
          <strong>{html.escape(c['name'])}</strong>
          <span class="card-track">{html.escape(c['track'])}</span>
          <div class="company-card-foot">
            <span>{price(c.get('current_price', c['start_price']))} 元 · {cap(c['current_market_cap'])}</span>
            <span>空间 {html.escape(c['space'])}</span>
          </div>
        </a>
        """.strip()
        for c in companies
    )

    rows = "\n".join(
        f"""
        <tr data-index="{idx}" data-id="{c['id']}" data-search="{html.escape((c['name'] + ' ' + c['code'] + ' ' + c['track']).lower())}"
            data-price="{float(c.get('current_price', c['start_price'])):.4f}"
            data-cap="{float(c['current_market_cap']):.4f}"
            data-change="{pct_number(c.get('change_from_start')) or 0:.4f}"
            data-drawdown="{pct_number(c.get('drawdown_from_recent_high')) or 0:.4f}"
            data-targetcap="{float(c['year_end_market_cap']):.4f}"
            data-space="{pct_number(c.get('space')) or 0:.4f}"
            data-score="{float(c.get('recommendation_score', 0)):.2f}">
          <td>{dashboard_company_cell(c)}</td>
          <td class="track-cell">{html.escape(c['track'])}</td>
          <td class="baseline metric-cell">{price(c['start_price'])}</td>
          <td class="baseline metric-cell">{cap(c['start_market_cap'])}</td>
          <td class="metric-cell"><span class="num-strong">{price(c.get('current_price', c['start_price']))}</span></td>
          <td class="metric-cell"><span class="num-strong">{cap(c['current_market_cap'])}</span></td>
          <td class="metric-cell"><span class="num-plain">{html.escape(c['change_from_start'])}</span></td>
          <td class="metric-cell"><span class="num-plain">{cap(c['year_end_market_cap'])}</span></td>
          <td class="metric-cell">{ranked_metric(c['space'], 'up', c.get('upside_rank'))}</td>
          <td class="metric-cell"><span class="score-pill">{float(c['recommendation_score']):.1f}</span>{fmt_score_delta(float(c['recommendation_score']), c.get('prev_recommendation_score'))}</td>
          <td class="metric-cell"><button class="excerpt-trigger" type="button" data-drawer-id="{c['id']}">摘录</button></td>
        </tr>
        """.strip()
        for idx, c in enumerate(dashboard_companies)
    )

    excerpt_cards = "\n".join(
        f"""
        <article class="e-card" data-index="{idx}" data-search="{html.escape((c['name'] + ' ' + c['code'] + ' ' + c['track']).lower())}"
            data-price="{float(c.get('current_price', c['start_price'])):.4f}"
            data-cap="{float(c['current_market_cap']):.4f}"
            data-change="{pct_number(c.get('change_from_start')) or 0:.4f}"
            data-drawdown="{pct_number(c.get('drawdown_from_recent_high')) or 0:.4f}"
            data-targetcap="{float(c['year_end_market_cap']):.4f}"
            data-space="{pct_number(c.get('space')) or 0:.4f}"
            data-score="{float(c.get('recommendation_score', 0)):.2f}">
          <div class="e-card-head">
            <div>
              <a class="e-card-title" href="#{c['id']}" data-target="{c['id']}">{html.escape(c['name'])}</a>
              <div class="e-card-sub"><span class="ticker-mono" style="display:inline;margin-right:6px;">{html.escape(c['code'])}</span>{html.escape(c['track'])}</div>
            </div>
            <span class="score-pill">{float(c['recommendation_score']):.1f}</span>
          </div>
          <div class="e-card-kpis">
            <div class="e-kpi"><span>{quote_day} 收盘价</span><strong>{price(c.get('current_price', c['start_price']))} 元</strong></div>
            <div class="e-kpi"><span>{quote_day} 市值</span><strong>{cap(c['current_market_cap'])}</strong></div>
            <div class="e-kpi"><span>27Q1 合理</span><strong>{cap(c['year_end_market_cap'])}</strong></div>
            <div class="e-kpi"><span>至 27Q1 空间</span><strong>{html.escape(c['space'])}</strong></div>
          </div>
          <div>{format_source_note(c['source_note'], c['recommendation_score'])}</div>
        </article>
        """.strip()
        for idx, c in enumerate(dashboard_companies)
    )

    mobile_cards = "\n".join(
        f"""
        <div class="m-card" data-index="{idx}" data-search="{html.escape((c['name'] + ' ' + c['code'] + ' ' + c['track']).lower())}"
             data-price="{float(c.get('current_price', c['start_price'])):.4f}"
             data-cap="{float(c['current_market_cap']):.4f}"
             data-change="{pct_number(c.get('change_from_start')) or 0:.4f}"
             data-drawdown="{pct_number(c.get('drawdown_from_recent_high')) or 0:.4f}"
             data-targetcap="{float(c['year_end_market_cap']):.4f}"
             data-space="{pct_number(c.get('space')) or 0:.4f}"
             data-score="{float(c.get('recommendation_score', 0)):.2f}">
          <div class="m-card-head">
            <a href="#{c['id']}" data-target="{c['id']}">{html.escape(c['name'])}</a>
            <small>{html.escape(c['code'])} · 推荐 {float(c['recommendation_score']):.1f}</small>
          </div>
          <div class="m-card-track">{html.escape(c['track'])}</div>
          <div class="m-card-grid">
            <div class="m-kpi"><span>{quote_day} 收盘价</span><strong>{price(c.get('current_price', c['start_price']))} 元</strong></div>
            <div class="m-kpi"><span>{quote_day} 市值</span><strong>{cap(c['current_market_cap'])}</strong></div>
            <div class="m-kpi"><span>距 07/17</span><strong>{html.escape(c['change_from_start'])}</strong></div>
            <div class="m-kpi"><span>27Q1 合理</span><strong>{cap(c['year_end_market_cap'])}</strong></div>
            <div class="m-kpi"><span>至 27Q1 空间</span><strong>{ranked_metric(c['space'], 'up', c.get('upside_rank'))}</strong></div>
            <div class="m-kpi"><span>27Q1 推荐</span><strong>{float(c['recommendation_score']):.1f}{fmt_score_delta(float(c['recommendation_score']), c.get('prev_recommendation_score'))}</strong></div>
          </div>
          <details>
            <summary>查看研报摘录（07/17 起点 {price(c['start_price'])} 元 / {cap(c['start_market_cap'])}）</summary>
            <div style="margin-top:6px;">{format_source_note(c['source_note'], c['recommendation_score'])}</div>
          </details>
        </div>
        """.strip()
        for idx, c in enumerate(dashboard_companies)
    )

    drawer_payload = {
        c["id"]: {
            "kind": "core",
            "id": c["id"],
            "name": c["name"],
            "code": c["code"],
            "track": c["track"],
            "kpis": [
                ["最新收盘价", f"{price(c.get('current_price', c['start_price']))} 元"],
                ["最新市值", cap(c["current_market_cap"])],
                ["距 07/17", c["change_from_start"]],
                ["27Q1 合理市值", cap(c["year_end_market_cap"])],
                ["至 27Q1 空间", c["space"]],
                ["27Q1 推荐指数", f"{float(c['recommendation_score']):.1f}"],
            ],
            "bodyHtml": format_source_note(c["source_note"], c["recommendation_score"]),
            "reportId": c["id"],
        }
        for c in dashboard_companies
    }

    # Build 2027Q1 full-market ratings data, table rows, mobile cards & drawer entries
    ratings_quote_iso, ratings_quote_day, ratings_market_meta = apply_ratings_market_data(
        ratings_records, ratings_data.get("report_date", "2026-12-25")
    )
    cat_counts: dict[str, int] = {}
    for rec in ratings_records:
        cat_counts[rec["category"]] = cat_counts.get(rec["category"], 0) + 1
    cat_chips_html = "\n".join(
        [f'<button class="filter-chip active" type="button" data-cat="ALL">全部 ({ratings_count})</button>']
        + [
            f'<button class="filter-chip" type="button" data-cat="{html.escape(cat)}">{html.escape(cat)} ({cnt})</button>'
            for cat, cnt in cat_counts.items()
        ]
    )
    strong_count = sum(1 for r in ratings_records if r["score"] >= 7.5)
    pos_space_count = sum(1 for r in ratings_records if (r.get("space_27q1_pct") or 0) > 0)
    avg_rating_score = (
        f"{sum(r['score'] for r in ratings_records) / ratings_count:.2f}"
        if ratings_count
        else "-"
    )

    ratings_rows_list = []
    ratings_mobile_list = []
    for idx, r in enumerate(ratings_records):
        rid = f"r-{idx}"
        score_val = float(r["score"])
        prev_val = r.get("prev_score")
        delta_val = r.get("score_delta")
        space_val = float(r.get("space_27q1_pct", 0))
        pe26_num = r["pe_26"] if isinstance(r["pe_26"], (int, float)) else 99999
        pe27_num = r["pe_27"] if isinstance(r["pe_27"], (int, float)) else 99999
        p26_num = r["profit_26_yi"] if isinstance(r["profit_26_yi"], (int, float)) else -99999
        p27_num = r["profit_27_yi"] if isinstance(r["profit_27_yi"], (int, float)) else -99999
        score_cls = "score-pill score-high" if score_val >= 7.5 else ("score-pill score-low" if score_val <= 6.0 else "score-pill")
        space_cls = "space-pos" if space_val > 0 else ("space-neg" if space_val < 0 else "num-plain")
        space_str = f"{space_val:+.1f}%"
        ticker_disp = f"{r['code']}.{r['market']}" if r.get("code") and r.get("market") else ""
        ccy_tag = " HK$" if r.get("currency") == "HKD" else ""
        search_blob = html.escape(f"{r['name']} {ticker_disp} {r.get('code', '')} {r['category']} {r['note']}".lower())
        core_id = r.get("core_id") or ""
        ticker_html = f'<span class="ticker-mono">{html.escape(ticker_disp)}</span>' if ticker_disp else ""
        name_cell = (
            f'<a class="company-link" href="#{core_id}" data-target="{core_id}">{html.escape(r["name"])}<span class="core-badge">核心池</span></a>{ticker_html}'
            if core_id
            else f'<strong class="company-link">{html.escape(r["name"])}</strong>{ticker_html}'
        )
        ratings_rows_list.append(
            f"""
            <tr data-index="{idx}" data-cat="{html.escape(r['category'])}" data-core="{1 if core_id else 0}"
                data-search="{search_blob}" data-score="{score_val:.2f}" data-delta="{delta_val if delta_val is not None else 0:.2f}"
                data-space="{space_val:.2f}" data-cap="{float(r['market_cap_yi']):.2f}"
                data-targetcap="{float(r['target_cap_27q1_yi']):.2f}" data-p26="{p26_num:.2f}" data-p27="{p27_num:.2f}"
                data-pe26="{pe26_num:.2f}" data-pe27="{pe27_num:.2f}">
              <td>{name_cell}</td>
              <td class="track-cell">{html.escape(r['category'])}</td>
              <td class="metric-cell"><span class="num-strong">{fmt_price_1dp(r['price'])}{ccy_tag}</span></td>
              <td class="metric-cell"><span class="num-strong">{fmt_int(r['market_cap_yi'], ' 亿')}</span></td>
              <td class="metric-cell"><span class="num-plain">{fmt_price_1dp(r['profit_26_yi'])}</span></td>
              <td class="metric-cell"><span class="num-plain">{fmt_price_1dp(r['profit_27_yi'])}</span></td>
              <td class="metric-cell"><span class="num-plain">{fmt_int(r['pe_26'])}</span></td>
              <td class="metric-cell"><span class="num-plain">{fmt_int(r['pe_27'])}</span></td>
              <td class="metric-cell"><span class="num-plain">{fmt_int(r['pe_std_27q1'])}</span></td>
              <td class="metric-cell"><span class="num-plain">{fmt_int(r['target_cap_27q1_yi'], ' 亿')}</span></td>
              <td class="metric-cell"><span class="{space_cls}">{space_str}</span></td>
              <td class="metric-cell"><span class="{score_cls}">{score_val:.1f}</span>{fmt_score_delta(score_val, prev_val)}</td>
              <td class="metric-cell"><button class="excerpt-trigger" type="button" data-drawer-id="{rid}">点评</button></td>
            </tr>
            """.strip()
        )
        m_title = (
            f'<a href="#{core_id}" data-target="{core_id}">{html.escape(r["name"])}<span class="core-badge">核心池</span></a>'
            if core_id
            else f'<strong>{html.escape(r["name"])}</strong>'
        )
        chg_ref = float(r.get("change_from_ref_pct") or 0)
        chg_ref_str = f"{chg_ref:+.1f}%"
        ratings_mobile_list.append(
            f"""
            <div class="m-card" data-index="{idx}" data-cat="{html.escape(r['category'])}" data-core="{1 if core_id else 0}"
                 data-search="{search_blob}" data-score="{score_val:.2f}" data-delta="{delta_val if delta_val is not None else 0:.2f}"
                 data-space="{space_val:.2f}" data-cap="{float(r['market_cap_yi']):.2f}"
                 data-targetcap="{float(r['target_cap_27q1_yi']):.2f}" data-p26="{p26_num:.2f}" data-p27="{p27_num:.2f}"
                 data-pe26="{pe26_num:.2f}" data-pe27="{pe27_num:.2f}">
              <div class="m-card-head">
                {m_title}
                <small><span class="{score_cls}">{score_val:.1f}</span>{fmt_score_delta(score_val, prev_val)}</small>
              </div>
              <div class="m-card-track">{html.escape(r['category'])}{(' · ' + html.escape(ticker_disp)) if ticker_disp else ''} · {ratings_quote_day} {fmt_price_1dp(r['price'])}{ccy_tag} / {fmt_int(r['market_cap_yi'], ' 亿')}（较 12.25 {chg_ref_str}）</div>
              <div class="m-card-grid">
                <div class="m-kpi"><span>26 / 27 利润</span><strong>{fmt_price_1dp(r['profit_26_yi'])} / {fmt_price_1dp(r['profit_27_yi'])}</strong></div>
                <div class="m-kpi"><span>27Q1 合理</span><strong>{fmt_int(r['target_cap_27q1_yi'], ' 亿')}</strong></div>
                <div class="m-kpi"><span>至 27Q1 空间</span><strong class="{space_cls}">{space_str}</strong></div>
                <div class="m-kpi"><span>26 前瞻 PE</span><strong>{fmt_int(r['pe_26'])}</strong></div>
                <div class="m-kpi"><span>27 前瞻 PE</span><strong>{fmt_int(r['pe_27'])}</strong></div>
                <div class="m-kpi"><span>27Q1 PE 线</span><strong>{fmt_int(r['pe_std_27q1'])}</strong></div>
              </div>
              <details>
                <summary>查看 2027Q1 完整评估说明</summary>
                <div class="excerpt-line" style="margin-top:6px;">{html.escape(r['note'])}</div>
              </details>
            </div>
            """.strip()
        )
        prev_txt = f"{prev_val:.1f} → {score_val:.1f}" if prev_val is not None else f"新增 → {score_val:.1f}"
        drawer_payload[rid] = {
            "kind": "rating",
            "id": rid,
            "name": r["name"],
            "code": f"{ticker_disp} · {r['category']}" if ticker_disp else f"2027Q1 评估 · {r['category']}",
            "track": f"行情时间 {r.get('quote_time', ratings_quote_iso)}",
            "kpis": [
                [f"{ratings_quote_day} 收盘价", f"{fmt_price_1dp(r['price'])}{ccy_tag}"],
                [f"{ratings_quote_day} 市值", fmt_int(r["market_cap_yi"], " 亿")],
                ["较 12.25 涨跌", f"{chg_ref_str}（原 {fmt_price_1dp(r['ref_price'])}）"],
                ["27Q1 合理市值", fmt_int(r["target_cap_27q1_yi"], " 亿")],
                ["实时 27Q1 空间", space_str],
                ["26 / 27 利润(亿)", f"{fmt_price_1dp(r['profit_26_yi'])} / {fmt_price_1dp(r['profit_27_yi'])}"],
                ["26 / 27 前瞻PE", f"{fmt_int(r['pe_26'])} / {fmt_int(r['pe_27'])}"],
                ["27Q1 PE 标准线", f"{fmt_int(r['pe_std_27q1'])}（TTM {r['ttm_range']}）"],
                ["推荐指数变化", prev_txt],
            ],
            "bodyHtml": (
                f'<div class="excerpt-head"><strong>2027Q1 点评说明</strong>'
                f'<span class="excerpt-date-chip">{html.escape(ratings_data.get("report_date", "2026-12-25"))}</span></div>'
                f'<div class="excerpt-line"><span class="ver-tag ver-latest">27Q1</span>{html.escape(r["note"])}</div>'
            ),
            "reportId": core_id or "",
        }

    ratings_rows_html = "\n".join(ratings_rows_list)
    ratings_mobile_html = "\n".join(ratings_mobile_list)
    drawer_json = json.dumps(drawer_payload, ensure_ascii=False).replace("</", "<\\/")

    view_titles = {"home": "研究首页", "dashboard": "核心公司池", "ratings": "2027Q1 全市场评分表"}
    company_view_blocks = []
    for c in companies:
        view_titles[c["id"]] = f"公司研报 / {c['name']}"
        anchored_html, chapters = inject_chapter_anchors(c["id"], c["content"])
        toc_html = ""
        if chapters:
            toc_chips = "".join(
                f'<button class="toc-chip" type="button" data-scroll-to="{anchor}">{html.escape(label)}</button>'
                for anchor, label in chapters
            )
            toc_html = f'<nav class="chapter-toc" aria-label="章节目录">{toc_chips}</nav>'
        company_view_blocks.append(
            f"""
            <article class="view research-article" id="{c['id']}">
              <div class="article-head">
                <div>
                  <p class="eyebrow">{html.escape(c['code'])} · {html.escape(c['track'])}</p>
                  <h1>{html.escape(c['name'])}</h1>
                </div>
                <a class="btn-soft" href="#dashboard" data-target="dashboard">← 返回仪表盘</a>
              </div>
              <div class="quote-strip">
                <div class="quote-kpi"><span>{quote_day} 收盘价</span><strong>{price(c.get('current_price', c['start_price']))} 元</strong></div>
                <div class="quote-kpi"><span>{quote_day} 市值</span><strong>{cap(c['current_market_cap'])}</strong></div>
                <div class="quote-kpi"><span>距 07/17 变化</span><strong>{html.escape(c['change_from_start'])}</strong></div>
                <div class="quote-kpi"><span>27Q1 合理市值</span><strong>{cap(c['year_end_market_cap'])}</strong></div>
                <div class="quote-kpi"><span>目前至 27Q1 空间</span><strong>{html.escape(c['space'])}</strong></div>
                <div class="quote-kpi"><span>27Q1 推荐指数</span><strong>{float(c['recommendation_score']):.1f}</strong></div>
              </div>
              {toc_html}
              <div class="markdown-body">{anchored_html}</div>
            </article>
            """.strip()
        )
    company_views = "\n".join(company_view_blocks)
    view_titles_json = json.dumps(view_titles, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{SITE_TITLE}</title>
  <meta name="description" content="个人研究用 A 股公司跟踪：公司池市值仪表盘与驱动因素研读，不构成投资建议。">
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%237257e8'/%3E%3Cpath d='M6 22l6-6.5 4.5 3.5L25 9.5' stroke='%23fbfaf7' stroke-width='2.8' fill='none' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Serif+Display&family=Inter:wght@400;500;600;700&family=Roboto+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <style>{base_css()}</style>
  <script>
    (function () {{
      var pref = localStorage.getItem("pw-theme") || "light";
      var dark = pref === "dark" || (pref === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);
      document.documentElement.classList.toggle("dark", dark);
    }})();
  </script>
</head>
<body>
  <div class="mobile-bar">
    <div class="mobile-top">
      <div class="mobile-brand">
        <div class="brand-mark">{brand_svg}</div>
        <strong>{SITE_TITLE}</strong>
      </div>
      <div class="mobile-top-actions">
        <button class="mobile-menu-button" id="mobileThemeBtn" type="button" aria-label="切换明暗主题">☀/☾</button>
        <button class="mobile-menu-button" id="mobileMenuButton" type="button" aria-expanded="false" aria-controls="mobileMenu">目录</button>
      </div>
    </div>
    <nav class="mobile-quick" aria-label="常用入口">
      {mobile_main}
    </nav>
    <div class="mobile-menu" id="mobileMenu" hidden>
      <p class="mobile-menu-title">页面入口</p>
      <div class="mobile-menu-grid">{mobile_menu_main}</div>
      <p class="mobile-menu-title" style="margin-top:12px;">公司研报</p>
      <div class="mobile-company-grid">{mobile_companies}</div>
    </div>
  </div>

  <div class="app">
    <aside class="sidebar">
      <a class="brand" href="#home" data-target="home">
        <div class="brand-mark">{brand_svg}</div>
        <div class="brand-text">
          <strong>A-Share Tracker</strong>
          <span>2027 Q1 评估追踪</span>
        </div>
      </a>
      <nav class="nav-group" aria-label="主导航">
        {nav_main}
      </nav>
      <div class="nav-divider"></div>
      <div class="nav-section-label">
        <span>公司研报</span>
        <span>27Q1 空间</span>
      </div>
      <nav class="nav-scroll" aria-label="公司目录">
        {nav_companies}
      </nav>
      <div class="sidebar-foot">
        <div class="status-card">
          <div class="status-card-top">
            <span>行情快照</span>
            <span class="status-pill">{html.escape(quote_day)}</span>
          </div>
          <small>{html.escape(quote_iso)} · {html.escape(compact_validation[:6])}</small>
        </div>
        <div class="theme-switch" role="group" aria-label="外观主题">
          <button class="theme-btn" type="button" data-theme="light">亮色</button>
          <button class="theme-btn" type="button" data-theme="dark">暗色</button>
          <button class="theme-btn" type="button" data-theme="system">自动</button>
        </div>
      </div>
    </aside>

    <div class="main-col">
      <header class="topbar">
        <div class="topbar-left">
          <button class="circle-back" id="topbarBack" type="button" aria-label="返回仪表盘" hidden>←</button>
          <span class="topbar-crumb" id="topbarCrumb">公司池仪表盘</span>
        </div>
        <div class="topbar-meta">
          <span class="topbar-pill">行情日 {html.escape(quote_iso)}</span>
          <span class="topbar-pill">{html.escape(compact_validation)}</span>
        </div>
      </header>

      <main class="content">
        <div class="view" id="home">
          <header class="hero-card">
            <div>
              <p class="eyebrow">2026 H2 Equity Research</p>
              <h1 class="hero-title">{SITE_TITLE}</h1>
              <p class="lead">本页面以吴梓豪「半导体大佬的会议室」2026H2 A+H 股观察池为基础，接入 {len(companies)} 家公司的个人驱动因素研读资料。用于长期理解公司、跟踪产业变化与记录市值相对起点演变，不构成投资建议。</p>
              <div class="hero-actions">
                <a class="btn-ink" href="#dashboard" data-target="dashboard">进入核心公司池 →</a>
                <a class="btn-soft" href="#ratings" data-target="ratings">浏览 2027Q1 全市场 {ratings_count} 股</a>
              </div>
            </div>
            <div class="hero-metrics">
              <div class="metric-tile"><span>观察池规模</span><strong>{len(companies)} 家公司</strong></div>
              <div class="metric-tile"><span>最新行情日</span><strong>{html.escape(quote_iso)}</strong></div>
              <div class="metric-tile"><span>更新节奏</span><strong>工作日收盘</strong></div>
              <div class="metric-tile"><span>校验状态</span><strong>{html.escape(compact_validation[:6])}</strong></div>
            </div>
          </header>

          <section class="paper-card prose-block" style="margin-top:18px;">
            <p class="eyebrow">Market Structure</p>
            <h2>AI 市场中的资金机制观察</h2>
            <p>当前 AI 驱动的牛市并非纯粹由基本面支撑，而是由动量交易（Momentum Trading）自我强化机制推动。当市场上涨过度集中于少数龙头（如美股“七姐妹”、韩国三星/海力士）时，一旦基本面出现裂缝，动量反转将触发<strong>连锁式去杠杆</strong>，导致踩踏式下跌。韩国市场因结构更脆弱，风险高于美国。</p>
            <p>每一轮大行情都需要一个真实的基本面方向。没有 AI 产业趋势，就不会有最早的一批买家；没有利润和资本开支的兑现，趋势也不可能维持这么久。牛市里，基本面负责点火，资金结构决定火势。消息制造第一批买家，业绩排名、基准压力和产品规则制造后面的买家。下跌时也是一样：消息制造第一批卖家，趋势、波动率、融资和赎回制造后面的卖家。所以动量把牛市推高后，也必然会把下跌变成踩踏，这是机制决定的。</p>
            <p>虽然吴梓豪大佬的逻辑扎实，AI 依然是未来，但股市里的 AI，需要一百分的谨慎。</p>
          </section>

          <section class="paper-card" style="margin-top:18px;">
            <p class="eyebrow">Company Pool</p>
            <h2>{len(companies)} 家公司研报入口</h2>
            <p class="lead">点击任意卡片直接切换到对应公司深度驱动因素研报，顶部附带最新收盘价与估值空间。</p>
            <div class="company-grid">{home_cards}</div>
          </section>
        </div>

        <section class="view" id="dashboard">
          <div class="dash-head">
            <p class="eyebrow">Dashboard · 2027Q1 评估口径</p>
            <h1>核心公司池市值跟踪仪表盘</h1>
            <p class="lead">核心 11 家公司以 2026-07-17 为起点，工作日 15:35 收盘后自动更新最新价与总市值；合理市值与推荐指数已更新至 2026-12-25《2027 Q1 投资建议》版。</p>
            <div class="dash-meta-line">{market_note}</div>
          </div>

          <div class="summary-grid">
            <div class="summary-tile">
              <span>跟踪标的</span>
              <strong>{len(dashboard_companies)} 家 A 股</strong>
              <small>均已接入深度驱动因素研报</small>
            </div>
            <div class="summary-tile">
              <span>池内平均距起点</span>
              <strong>{html.escape(avg_change)}</strong>
              <small>基准日：2026-07-17</small>
            </div>
            <div class="summary-tile">
              <span>27Q1 空间最大</span>
              <strong>{html.escape(top_space_co['space'])}</strong>
              <small>{html.escape(top_space_co['name'])}（{cap(top_space_co['current_market_cap'])} → {cap(top_space_co['year_end_market_cap'])}）</small>
            </div>
            <div class="summary-tile">
              <span>27Q1 推荐最高</span>
              <strong>{float(top_score_co['recommendation_score']):.1f} 分</strong>
              <small>{html.escape(top_score_co['name'])} · {html.escape(top_score_co['track'])}</small>
            </div>
          </div>

          <div class="search-row">
            <div class="search-input-wrap">
              <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
              <input class="dashboard-search" id="dashboardSearch" type="search" placeholder="搜索公司名称、代码或赛道（如 PCB、光通信、芯片）...">
            </div>
            <button class="btn-ink search-reset" id="searchResetBtn" type="button">重置</button>
          </div>

          <div class="tabs-toolbar">
            <div class="pw-tabs" role="tablist" aria-label="仪表盘视图">
              <button class="pw-tab active" type="button" role="tab" aria-selected="true" data-dash-tab="table">核心数据表</button>
              <button class="pw-tab" type="button" role="tab" aria-selected="false" data-dash-tab="cards">研究摘录卡片</button>
            </div>
            <div class="sort-group" id="sortGroup">
              <span class="sort-label">排序：</span>
              <button class="sort-btn active" type="button" data-sort="index" data-dir="asc">默认</button>
              <button class="sort-btn" type="button" data-sort="score" data-dir="desc">推荐指数</button>
              <button class="sort-btn" type="button" data-sort="space" data-dir="desc">27Q1 空间</button>
              <button class="sort-btn" type="button" data-sort="change" data-dir="desc">距起点</button>
              <button class="sort-btn" type="button" data-sort="cap" data-dir="desc">最新市值</button>
            </div>
          </div>

          <div id="tablePanel">
            <p class="table-caption">股价单位：元；市值单位：亿元（A 股口径，长飞光纤取 601869.SH）。点击列标题可排序，点击右侧「摘录」可展开历史研究观点。</p>
            <div class="table-wrap">
              <table id="dashboardTable">
                <thead>
                  <tr>
                    <th>公司</th>
                    <th>强相关方向</th>
                    <th class="baseline metric-cell">07/17 股价</th>
                    <th class="baseline metric-cell">07/17 市值</th>
                    <th class="metric-cell sortable" data-sort="price">{quote_day} 收盘价</th>
                    <th class="metric-cell sortable" data-sort="cap">{quote_day} 市值</th>
                    <th class="metric-cell sortable" data-sort="change">距起点变化</th>
                    <th class="metric-cell sortable" data-sort="targetcap">27Q1 合理</th>
                    <th class="metric-cell sortable" data-sort="space">至 27Q1 空间</th>
                    <th class="metric-cell sortable" data-sort="score">推荐(变化)</th>
                    <th class="metric-cell">观点</th>
                  </tr>
                </thead>
                <tbody id="dashboardBody">{rows}</tbody>
              </table>
            </div>
          </div>

          <div id="cardsPanel" class="panel-hidden">
            <div class="excerpt-cards-grid" id="excerptCardsGrid">{excerpt_cards}</div>
          </div>

          <div class="mobile-cards" id="mobileCards">{mobile_cards}</div>

          <p class="note">「27Q1 合理」与推荐指数取自 2026-12-25《2027 Q1 投资建议》表的中间市值估算（括号内为相对 11.01 版推荐指数变化）；摘录按时间倒序展示，历史买点均为当时观点，不构成投资建议。徽章说明：绿色为「至 27Q1 空间」前 3 名。</p>
        </section>

        <section class="view" id="ratings">
          <div class="dash-head">
            <p class="eyebrow">2027 Q1 Full Market Ratings · 评估版 {html.escape(ratings_data.get('report_date', '2026-12-25'))}</p>
            <h1>2027Q1 全市场评分表</h1>
            <p class="lead">完整收录吴梓豪《2027 Q1 投资建议 - A+H股》全部 {ratings_count} 家标的；工作日 15:35 自动同步收盘价与总市值，并实时重算 26/27 前瞻 PE 与 27Q1 空间。</p>
            <div class="dash-meta-line">{html.escape(ratings_market_meta)}</div>
          </div>

          <div class="summary-grid">
            <div class="summary-tile">
              <span>覆盖标的</span>
              <strong>{ratings_count} 家 A+H 股</strong>
              <small>82 只 A 股 + 7 只港股 · {len(cat_counts)} 个赛道</small>
            </div>
            <div class="summary-tile">
              <span>强推标的（≥ 7.5）</span>
              <strong>{strong_count} 家</strong>
              <small>点击下方筛选一键查看</small>
            </div>
            <div class="summary-tile">
              <span>27Q1 正空间标的</span>
              <strong>{pos_space_count} 家</strong>
              <small>按 {html.escape(ratings_quote_iso)} 收盘市值实时测算</small>
            </div>
            <div class="summary-tile">
              <span>全表平均推荐指数</span>
              <strong>{avg_rating_score} 分</strong>
              <small>满分 10 分（弱 1 ~ 强 10）</small>
            </div>
          </div>

          <div class="search-row">
            <div class="search-input-wrap">
              <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
              <input class="dashboard-search" id="ratingsSearch" type="search" placeholder="搜索股票名、代码、赛道或点评关键词（如 688981、Rubin、CPO、解禁、存储）...">
            </div>
            <button class="btn-ink search-reset" id="ratingsResetBtn" type="button">重置</button>
          </div>

          <div class="filter-bar" id="ratingsTierBar" aria-label="评分分段筛选">
            <span class="sort-label">分组：</span>
            <button class="filter-chip tier-chip active" type="button" data-tier="all">全部</button>
            <button class="filter-chip tier-chip" type="button" data-tier="strong">≥ 7.5 强推</button>
            <button class="filter-chip tier-chip" type="button" data-tier="focus">≥ 7.0 重点</button>
            <button class="filter-chip tier-chip" type="button" data-tier="caution">≤ 6.0 谨慎</button>
            <button class="filter-chip tier-chip" type="button" data-tier="core">核心池 11 家</button>
          </div>

          <div class="filter-bar" id="ratingsCatBar" aria-label="概念类型筛选">
            {cat_chips_html}
          </div>

          <div class="tabs-toolbar" style="border-bottom:1px solid var(--pw-line);margin-bottom:10px;">
            <div class="ratings-count-bar" style="margin:0;padding-bottom:8px;">
              <span>当前匹配：<strong id="ratingsMatchCount">{ratings_count}</strong> / {ratings_count} 家</span>
            </div>
            <div class="sort-group" id="ratingsSortGroup">
              <span class="sort-label">排序：</span>
              <button class="sort-btn active" type="button" data-rsort="index" data-rdir="asc">原表顺序</button>
              <button class="sort-btn" type="button" data-rsort="score" data-rdir="desc">推荐指数</button>
              <button class="sort-btn" type="button" data-rsort="space" data-rdir="desc">27Q1 空间</button>
              <button class="sort-btn" type="button" data-rsort="pe27" data-rdir="asc">27 前瞻 PE</button>
              <button class="sort-btn" type="button" data-rsort="targetcap" data-rdir="desc">27Q1 合理市值</button>
              <button class="sort-btn" type="button" data-rsort="delta" data-rdir="desc">评分变化</button>
            </div>
          </div>

          <div class="table-wrap" id="ratingsTableWrap">
            <table id="ratingsTable">
              <thead>
                <tr>
                  <th>股票名</th>
                  <th>概念类型</th>
                  <th class="metric-cell">{ratings_quote_day} 收盘价</th>
                  <th class="metric-cell sortable" data-rsort="cap">{ratings_quote_day} 市值</th>
                  <th class="metric-cell sortable" data-rsort="p26">26 利润</th>
                  <th class="metric-cell sortable" data-rsort="p27">27 利润</th>
                  <th class="metric-cell sortable" data-rsort="pe26">26 PE</th>
                  <th class="metric-cell sortable" data-rsort="pe27">27 PE</th>
                  <th class="metric-cell">PE 线</th>
                  <th class="metric-cell sortable" data-rsort="targetcap">27Q1 合理</th>
                  <th class="metric-cell sortable" data-rsort="space">27Q1 空间</th>
                  <th class="metric-cell sortable" data-rsort="score">推荐(变化)</th>
                  <th class="metric-cell">说明</th>
                </tr>
              </thead>
              <tbody id="ratingsBody">{ratings_rows_html}</tbody>
            </table>
          </div>

          <div class="mobile-cards" id="ratingsMobileCards">{ratings_mobile_html}</div>

          <p class="note">数据来源：2026-12-25《2027 Q1 投资建议 - A+H股》评估表；股价、市值、前瞻 PE 与 27Q1 空间于每个交易日 15:35 收盘后与核心池同步自动更新（7 只港股标的带 HK$ 标记，并在 16:00 港股收盘后自动补录终盘价；中芯国际、华虹沿用原表 A+H 合并市值口径按最新收盘价同比例折算）；利润与市值单位为亿元，不构成投资建议。</p>
        </section>

        {company_views}
      </main>
    </div>
  </div>

  <div class="drawer-backdrop" id="drawerBackdrop" hidden></div>
  <aside class="drawer" id="excerptDrawer" aria-label="研报摘录抽屉" hidden>
    <div class="drawer-top">
      <div>
        <p class="eyebrow" id="drawerMeta"></p>
        <h2 id="drawerTitle"></h2>
      </div>
      <button class="drawer-close" id="drawerClose" type="button" aria-label="关闭">×</button>
    </div>
    <div class="drawer-kpis" id="drawerKpis"></div>
    <div class="drawer-body" id="drawerBody"></div>
    <div class="drawer-foot">
      <a class="btn-ink" id="drawerOpenReport" href="#dashboard">打开完整公司研报 →</a>
    </div>
  </aside>

  <button class="back-to-top" id="backToTop" type="button" hidden>↑ 顶部</button>

  <script>
    const DRAWER_DATA = {drawer_json};
    const VIEW_TITLES = {view_titles_json};
    const views = Array.from(document.querySelectorAll(".view"));
    const navLinks = Array.from(document.querySelectorAll("[data-target]"));
    const mobileMenuButton = document.getElementById("mobileMenuButton");
    const mobileMenu = document.getElementById("mobileMenu");
    const topbarBack = document.getElementById("topbarBack");
    const topbarCrumb = document.getElementById("topbarCrumb");
    const validIds = new Set(views.map((view) => view.id));

    function activate(id) {{
      const target = validIds.has(id) ? id : "dashboard";
      views.forEach((view) => view.classList.toggle("active", view.id === target));
      navLinks.forEach((link) => link.classList.toggle("active", link.dataset.target === target));
      if (topbarCrumb) topbarCrumb.textContent = VIEW_TITLES[target] || "{SITE_TITLE}";
      if (topbarBack) topbarBack.hidden = target === "home" || target === "dashboard" || target === "ratings";
      if (mobileMenu && mobileMenuButton) {{
        mobileMenu.hidden = true;
        mobileMenuButton.setAttribute("aria-expanded", "false");
      }}
      window.scrollTo(0, 0);
      requestAnimationFrame(() => window.scrollTo(0, 0));
    }}

    if (topbarBack) {{
      topbarBack.addEventListener("click", () => {{ location.hash = "#dashboard"; }});
    }}
    window.addEventListener("hashchange", () => activate(location.hash.slice(1)));
    if (mobileMenuButton && mobileMenu) {{
      mobileMenuButton.addEventListener("click", () => {{
        const opening = mobileMenu.hidden;
        mobileMenu.hidden = !opening;
        mobileMenuButton.setAttribute("aria-expanded", String(opening));
      }});
    }}
    activate(location.hash.slice(1) || "dashboard");

    // Theme Switcher (Podwise Light / Dark / System)
    (function () {{
      const buttons = Array.from(document.querySelectorAll(".theme-btn"));
      const mobileBtn = document.getElementById("mobileThemeBtn");
      const mq = window.matchMedia("(prefers-color-scheme: dark)");

      function applyTheme(pref) {{
        localStorage.setItem("pw-theme", pref);
        const dark = pref === "dark" || (pref === "system" && mq.matches);
        document.documentElement.classList.toggle("dark", dark);
        buttons.forEach((b) => b.classList.toggle("active", b.dataset.theme === pref));
      }}
      buttons.forEach((b) => b.addEventListener("click", () => applyTheme(b.dataset.theme)));
      if (mobileBtn) {{
        mobileBtn.addEventListener("click", () => {{
          const isDark = document.documentElement.classList.contains("dark");
          applyTheme(isDark ? "light" : "dark");
        }});
      }}
      mq.addEventListener("change", () => {{
        if ((localStorage.getItem("pw-theme") || "light") === "system") applyTheme("system");
      }});
      applyTheme(localStorage.getItem("pw-theme") || "light");
    }})();

    // Freshness Warning
    (function () {{
      const el = document.getElementById("quoteDate");
      const warn = document.getElementById("staleWarning");
      if (!el || !warn || !el.dataset.quoteDate || !/^\\d{{4}}-\\d{{2}}-\\d{{2}}$/.test(el.dataset.quoteDate)) return;
      const bj = new Date(Date.now() + 8 * 3600 * 1000);
      let expected = new Date(Date.UTC(bj.getUTCFullYear(), bj.getUTCMonth(), bj.getUTCDate()));
      if (bj.getUTCHours() * 60 + bj.getUTCMinutes() < 16 * 60 + 30) expected.setUTCDate(expected.getUTCDate() - 1);
      while ([0, 6].includes(expected.getUTCDay())) expected.setUTCDate(expected.getUTCDate() - 1);
      const quote = new Date(el.dataset.quoteDate + "T00:00:00Z");
      let lag = 0;
      for (let d = new Date(quote); d < expected; d.setUTCDate(d.getUTCDate() + 1)) {{
        if (![0, 6].includes(d.getUTCDay())) lag += 1;
      }}
      if (lag >= 2) {{
        warn.hidden = false;
        warn.textContent = `⚠ 行情已落后 ${{lag}} 个工作日（节假日可忽略）`;
      }}
    }})();

    // Dashboard Underline Tabs + Search + Sort
    (function () {{
      const tbody = document.getElementById("dashboardBody");
      const ecards = document.getElementById("excerptCardsGrid");
      const mcards = document.getElementById("mobileCards");
      const searchInput = document.getElementById("dashboardSearch");
      const resetBtn = document.getElementById("searchResetBtn");
      const sortBtns = Array.from(document.querySelectorAll("#sortGroup .sort-btn"));
      const sortThs = Array.from(document.querySelectorAll("#dashboardTable th.sortable"));
      const dashTabs = Array.from(document.querySelectorAll("[data-dash-tab]"));
      const tablePanel = document.getElementById("tablePanel");
      const cardsPanel = document.getElementById("cardsPanel");
      if (!tbody || !ecards || !mcards) return;

      let currentKey = "index";
      let currentDir = "asc";

      dashTabs.forEach((tab) => {{
        tab.addEventListener("click", () => {{
          const which = tab.dataset.dashTab;
          dashTabs.forEach((t) => {{
            const on = t.dataset.dashTab === which;
            t.classList.toggle("active", on);
            t.setAttribute("aria-selected", String(on));
          }});
          if (tablePanel) tablePanel.classList.toggle("panel-hidden", which !== "table");
          if (cardsPanel) cardsPanel.classList.toggle("panel-hidden", which !== "cards");
        }});
      }});

      function applySort(key, dir) {{
        currentKey = key;
        currentDir = dir;
        const factor = dir === "asc" ? 1 : -1;
        [tbody, ecards, mcards].forEach((container) => {{
          const items = Array.from(container.children);
          items.sort((a, b) => (parseFloat(a.dataset[key] || 0) - parseFloat(b.dataset[key] || 0)) * factor);
          items.forEach((el) => container.appendChild(el));
        }});
        sortBtns.forEach((btn) => {{
          const active = btn.dataset.sort === key;
          btn.classList.toggle("active", active);
          const base = btn.textContent.replace(/[ ↑↓]+$/, "");
          btn.textContent = active && key !== "index" ? `${{base}} ${{dir === "asc" ? "↑" : "↓"}}` : base;
        }});
      }}

      function applyFilter() {{
        const q = (searchInput ? searchInput.value : "").trim().toLowerCase();
        [tbody, ecards, mcards].forEach((container) => {{
          Array.from(container.children).forEach((el) => {{
            el.style.display = !q || (el.dataset.search || "").includes(q) ? "" : "none";
          }});
        }});
      }}

      sortBtns.forEach((btn) => {{
        btn.addEventListener("click", () => {{
          const key = btn.dataset.sort;
          const nextDir = currentKey === key && key !== "index"
            ? (currentDir === "desc" ? "asc" : "desc")
            : (btn.dataset.dir || "desc");
          applySort(key, nextDir);
        }});
      }});
      sortThs.forEach((th) => {{
        th.addEventListener("click", () => {{
          const key = th.dataset.sort;
          const nextDir = currentKey === key ? (currentDir === "desc" ? "asc" : "desc") : "desc";
          applySort(key, nextDir);
        }});
      }});
      if (searchInput) searchInput.addEventListener("input", applyFilter);
      if (resetBtn) {{
        resetBtn.addEventListener("click", () => {{
          if (searchInput) searchInput.value = "";
          applyFilter();
          applySort("index", "asc");
        }});
      }}
    }})();

    // Slide-Over Excerpt Drawer
    (function () {{
      const drawer = document.getElementById("excerptDrawer");
      const backdrop = document.getElementById("drawerBackdrop");
      const closeBtn = document.getElementById("drawerClose");
      const metaEl = document.getElementById("drawerMeta");
      const titleEl = document.getElementById("drawerTitle");
      const kpisEl = document.getElementById("drawerKpis");
      const bodyEl = document.getElementById("drawerBody");
      const openBtn = document.getElementById("drawerOpenReport");
      if (!drawer || !backdrop) return;

      function closeDrawer() {{
        drawer.hidden = true;
        backdrop.hidden = true;
      }}
      function openDrawer(id) {{
        const item = DRAWER_DATA[id];
        if (!item) return;
        metaEl.textContent = `${{item.code}} · ${{item.track}}`;
        titleEl.textContent = item.name;
        kpisEl.innerHTML = (item.kpis || [])
          .map(([k, v]) => `<div class="drawer-kpi"><span>${{k}}</span><strong>${{v}}</strong></div>`)
          .join("");
        bodyEl.innerHTML = item.bodyHtml || "";
        if (openBtn) {{
          if (item.reportId) {{
            openBtn.hidden = false;
            openBtn.setAttribute("href", `#${{item.reportId}}`);
            openBtn.dataset.target = item.reportId;
          }} else {{
            openBtn.hidden = true;
          }}
        }}
        drawer.hidden = false;
        backdrop.hidden = false;
      }}
      document.addEventListener("click", (ev) => {{
        const btn = ev.target.closest("[data-drawer-id]");
        if (btn) openDrawer(btn.dataset.drawerId);
      }});
      if (openBtn) openBtn.addEventListener("click", closeDrawer);
      if (closeBtn) closeBtn.addEventListener("click", closeDrawer);
      backdrop.addEventListener("click", closeDrawer);
      document.addEventListener("keydown", (ev) => {{ if (ev.key === "Escape") closeDrawer(); }});
    }})();

    // 2027Q1 Full Market Ratings: Filter + Search + Sort
    (function () {{
      const tbody = document.getElementById("ratingsBody");
      const mcards = document.getElementById("ratingsMobileCards");
      const searchInput = document.getElementById("ratingsSearch");
      const resetBtn = document.getElementById("ratingsResetBtn");
      const countEl = document.getElementById("ratingsMatchCount");
      const tierBtns = Array.from(document.querySelectorAll("#ratingsTierBar [data-tier]"));
      const catBtns = Array.from(document.querySelectorAll("#ratingsCatBar [data-cat]"));
      const sortBtns = Array.from(document.querySelectorAll("#ratingsSortGroup [data-rsort]"));
      const sortThs = Array.from(document.querySelectorAll("#ratingsTable th[data-rsort]"));
      if (!tbody || !mcards) return;

      let activeTier = "all";
      let activeCat = "ALL";
      let sortKey = "index";
      let sortDir = "asc";

      function matches(el, q) {{
        if (activeCat !== "ALL" && el.dataset.cat !== activeCat) return false;
        const sc = parseFloat(el.dataset.score || "0");
        if (activeTier === "strong" && sc < 7.5) return false;
        if (activeTier === "focus" && sc < 7.0) return false;
        if (activeTier === "caution" && sc > 6.0) return false;
        if (activeTier === "core" && el.dataset.core !== "1") return false;
        if (q && !(el.dataset.search || "").includes(q)) return false;
        return true;
      }}

      function applyFilters() {{
        const q = (searchInput ? searchInput.value : "").trim().toLowerCase();
        let shown = 0;
        Array.from(tbody.children).forEach((el) => {{
          const ok = matches(el, q);
          el.style.display = ok ? "" : "none";
          if (ok) shown += 1;
        }});
        Array.from(mcards.children).forEach((el) => {{
          el.style.display = matches(el, q) ? "" : "none";
        }});
        if (countEl) countEl.textContent = String(shown);
      }}

      function applySort(key, dir) {{
        sortKey = key;
        sortDir = dir;
        const factor = dir === "asc" ? 1 : -1;
        [tbody, mcards].forEach((container) => {{
          const items = Array.from(container.children);
          items.sort((a, b) => (parseFloat(a.dataset[key] || 0) - parseFloat(b.dataset[key] || 0)) * factor);
          items.forEach((el) => container.appendChild(el));
        }});
        sortBtns.forEach((btn) => {{
          const active = btn.dataset.rsort === key;
          btn.classList.toggle("active", active);
          const base = btn.textContent.replace(/[ ↑↓]+$/, "");
          btn.textContent = active && key !== "index" ? `${{base}} ${{dir === "asc" ? "↑" : "↓"}}` : base;
        }});
      }}

      tierBtns.forEach((btn) => {{
        btn.addEventListener("click", () => {{
          activeTier = btn.dataset.tier;
          tierBtns.forEach((b) => b.classList.toggle("active", b === btn));
          applyFilters();
        }});
      }});
      catBtns.forEach((btn) => {{
        btn.addEventListener("click", () => {{
          activeCat = btn.dataset.cat;
          catBtns.forEach((b) => b.classList.toggle("active", b === btn));
          applyFilters();
        }});
      }});
      sortBtns.forEach((btn) => {{
        btn.addEventListener("click", () => {{
          const key = btn.dataset.rsort;
          const nextDir = sortKey === key && key !== "index"
            ? (sortDir === "desc" ? "asc" : "desc")
            : (btn.dataset.rdir || "desc");
          applySort(key, nextDir);
        }});
      }});
      sortThs.forEach((th) => {{
        th.addEventListener("click", () => {{
          const key = th.dataset.rsort;
          const nextDir = sortKey === key ? (sortDir === "desc" ? "asc" : "desc") : (key === "pe26" || key === "pe27" ? "asc" : "desc");
          applySort(key, nextDir);
        }});
      }});
      if (searchInput) searchInput.addEventListener("input", applyFilters);
      if (resetBtn) {{
        resetBtn.addEventListener("click", () => {{
          activeTier = "all";
          activeCat = "ALL";
          if (searchInput) searchInput.value = "";
          tierBtns.forEach((b) => b.classList.toggle("active", b.dataset.tier === "all"));
          catBtns.forEach((b) => b.classList.toggle("active", b.dataset.cat === "ALL"));
          applySort("index", "asc");
          applyFilters();
        }});
      }}
    }})();

    // Smooth Chapter TOC Scroll + Back to Top
    document.addEventListener("click", (ev) => {{
      const chip = ev.target.closest("[data-scroll-to]");
      if (!chip) return;
      const target = document.getElementById(chip.dataset.scrollTo);
      if (target) target.scrollIntoView({{ behavior: "smooth", block: "start" }});
    }});
    (function () {{
      const btn = document.getElementById("backToTop");
      if (!btn) return;
      window.addEventListener("scroll", () => {{ btn.hidden = window.scrollY < 360; }}, {{ passive: true }});
      btn.addEventListener("click", () => window.scrollTo({{ top: 0, behavior: "smooth" }}));
    }})();
  </script>
</body>
</html>
"""


def write_single_page(base: Path, companies: list[dict], dashboard_companies: list[dict]) -> None:
    html_text = render(companies, dashboard_companies)
    (base / TARGET_HTML).write_text(html_text, encoding="utf-8", newline="\n")
    (base / "index.html").write_text(html_text, encoding="utf-8", newline="\n")


def main() -> None:
    dashboard_companies = prepare_dashboard_companies(prepare())
    trim_repeated_company_heading(dashboard_companies)
    write_single_page(OUTPUTS, dashboard_companies, dashboard_companies)
    write_single_page(DEST, dashboard_companies, dashboard_companies)


if __name__ == "__main__":
    main()
