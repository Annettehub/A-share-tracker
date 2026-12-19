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
    return text


def format_source_note(value: object, recommendation_score: object) -> str:
    """Render the recommendation score and date-tagged historical research excerpts."""
    note = html.escape(str(value)).strip()
    label_map = {
        "一更：": '<span class="ver-tag">07.17 一更</span>',
        "二更：": '<span class="ver-tag">08 月二更</span>',
        "三更：": '<span class="ver-tag ver-latest">09.07 三更</span>',
    }
    has_markers = bool(re.search(r"一更：|二更：|三更：", note))
    if not has_markers:
        updates = f'<div class="excerpt-line"><span class="ver-tag ver-latest">09.07 摘录</span>{note}</div>'
    else:
        parts = re.split(r"(一更：|二更：|三更：)", note)
        lines = []
        if parts[0].strip():
            lines.append(f'<div class="excerpt-line"><span class="ver-tag">08 月摘录</span>{parts[0].strip()}</div>')
        for idx in range(1, len(parts), 2):
            marker = parts[idx]
            body = parts[idx + 1].strip() if idx + 1 < len(parts) else ""
            if body:
                lines.append(f'<div class="excerpt-line">{label_map[marker]}{body}</div>')
        updates = "".join(lines)
    return (
        f'<div class="excerpt-head"><strong>本期推荐指数：{float(recommendation_score):.1f}</strong>'
        f'<span class="excerpt-date-chip">截至 2026-09-07 观点</span></div>{updates}'
    )


def summarize_validation(market_data: dict) -> str:
    """按每只标的的校验字段汇总，而不是对 validation 长文本做关键词匹配。

    旧实现匹配“校验源不可用”，但该短语属于固定说明文字、每次都会出现，
    导致页面永远显示“东方财富暂未返回”。
    """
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


def load_weekly_observations() -> dict | None:
    if not WEEKLY_OBSERVATIONS.exists():
        return None
    return json.loads(WEEKLY_OBSERVATIONS.read_text(encoding="utf-8"))


def render_observation_items(items: list[dict], fallback_items: list[str]) -> str:
    if not items:
        return "<ul>" + "".join(f"<li>{html.escape(item)}</li>" for item in fallback_items) + "</ul>"
    rendered = []
    for item in items:
        keywords = " / ".join(html.escape(str(keyword)) for keyword in item.get("matched_keywords", [])[:4])
        source_path = html.escape(str(item.get("source_path", "")))
        source_url = html.escape(str(item.get("source_url", "")))
        source_time = html.escape(str(item.get("source_commit_time", ""))[:10])
        rendered.append(
            f"""
            <div class="observation-item">
              <div class="observation-meta">{source_time} · {keywords}</div>
              <strong>{html.escape(str(item.get("title", "来源记录")))}</strong>
              <p>{html.escape(str(item.get("snippet", "")))}</p>
              <a href="{source_url}" target="_blank" rel="noopener">{source_path}</a>
            </div>
            """
        )
    return '<div class="observation-list">' + "\n".join(rendered) + "</div>"


def render_company_observations(data: dict | None, companies: list[dict]) -> str:
    fallback = [
        "公告、业绩预告、机构调研与订单线索",
        "每周市值相对 2026-07-17 起点变化",
        "与原始研究假设不一致的新增信息",
    ]
    if not data:
        return "<ul>" + "".join(f"<li>{item}</li>" for item in fallback) + "</ul>"

    groups = data.get("company_observations", {})
    blocks = []
    for company in companies:
        items = groups.get(company["name"], [])
        if not items:
            continue
        blocks.append(
            f"""
            <div class="company-observation-group">
              <h4>{html.escape(company["name"])}</h4>
              {render_observation_items(items, [])}
            </div>
            """
        )
    if not blocks:
        return "<ul>" + "".join(f"<li>{item}</li>" for item in fallback) + "</ul>"
    return "\n".join(blocks)


def dashboard_company_cell(company: dict) -> str:
    name = html.escape(str(company["name"]))
    code = html.escape(str(company["code"]))
    if company.get("content"):
        return f'<a href="#{company["id"]}" data-target="{company["id"]}">{name}</a><span>{code}</span>'
    return f'<strong class="plain-company">{name}</strong><span>{code}</span>'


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
            company["recent_high_price"] = float(quote.get("recent_high_price", 0))
            company["recent_high_date"] = quote.get("recent_high_date", "")
        company["quote_time"] = quote.get("quote_time", "")
    return data


def base_css() -> str:
    return """
:root {
  --bg: #f6f7f4;
  --paper: #ffffff;
  --ink: #172124;
  --muted: #58666b;
  --line: #d7dedb;
  --line-strong: #aab7b5;
  --teal: #0d6f68;
  --teal-dark: #084d49;
  --gold: #b2762b;
  --blue: #2d5f94;
  --baseline: #ecefed;
  --shade: #eef2f0;
}
* { box-sizing: border-box; }
html, body { min-height: 100%; }
body {
  margin: 0;
  font-family: "Inter", "Segoe UI", "Microsoft YaHei", Arial, sans-serif;
  background: var(--bg);
  color: var(--ink);
  letter-spacing: 0;
}
a { color: inherit; text-decoration: none; }
.stale-warning { color: #b4232a; font-weight: 600; }
.app { min-height: 100vh; display: grid; grid-template-columns: 286px minmax(0, 1fr); }
.sidebar {
  position: sticky; top: 0; height: 100vh; padding: 22px 18px; overflow: auto;
  background: #102426; color: #f4faf8; border-right: 1px solid #0b1b1d;
}
.brand { display: grid; gap: 8px; padding-bottom: 18px; border-bottom: 1px solid rgba(255,255,255,.16); margin-bottom: 18px; }
.brand strong { font-size: 18px; line-height: 1.35; }
.brand span { color: #b7cbc7; font-size: 12px; line-height: 1.5; }
.nav-section-title { margin: 18px 0 8px; font-size: 12px; color: #9fbbb6; text-transform: uppercase; }
.nav-main, .nav-company { display: grid; gap: 3px; padding: 10px 11px; border-radius: 6px; color: #edf7f4; }
.nav-main:hover, .nav-company:hover, .active { background: rgba(255,255,255,.09); }
.nav-company small { color: #a8c0bb; font-size: 11px; line-height: 1.35; }
.content { min-width: 0; padding: 28px 34px 56px; }
.view { display: none; }
.view.active { display: block; }
.hero, section, .research-article { background: var(--paper); border: 1px solid var(--line); border-radius: 8px; }
.hero { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(280px, .8fr); gap: 24px; align-items: end; padding: 26px; }
.eyebrow { margin: 0 0 8px; color: var(--teal-dark); font-size: 13px; font-weight: 700; }
h1 { margin: 0; font-size: 34px; line-height: 1.18; letter-spacing: 0; }
h2 { margin: 0; font-size: 24px; line-height: 1.3; }
.hero p, .section-head p, .note { color: var(--muted); line-height: 1.75; margin: 8px 0 0; }
.hero-metrics { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.metric { padding: 13px; border: 1px solid var(--line); border-radius: 6px; background: #fbfcfb; }
.metric span { display: block; color: var(--muted); font-size: 12px; margin-bottom: 6px; }
.metric strong { font-size: 18px; color: var(--ink); }
section, .research-article { padding: 24px 26px; }
.section-head, .article-head { display: flex; justify-content: space-between; gap: 18px; align-items: end; margin-bottom: 16px; }
.source-image { display: grid; gap: 12px; }
.source-image img { width: 100%; height: auto; border: 1px solid var(--line-strong); border-radius: 6px; background: #fff; }
.company-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-top: 18px; }
.company-card { min-height: 128px; display: grid; align-content: start; gap: 8px; padding: 14px; border: 1px solid var(--line); border-radius: 6px; background: #fbfcfb; }
.company-card:hover { border-color: var(--teal); box-shadow: 0 8px 20px rgba(16,36,38,.08); }
.company-card strong { font-size: 18px; color: var(--teal-dark); }
.company-card span, .company-card em { color: var(--muted); font-style: normal; font-size: 13px; line-height: 1.5; }
.card-kicker { color: var(--blue) !important; font-weight: 700; }
.table-wrap { width: 100%; overflow-x: auto; border: 1px solid var(--line); border-radius: 6px; }
table { width: 100%; min-width: 1490px; border-collapse: collapse; background: #fff; table-layout: fixed; }
.markdown-body .table-wrap { width: fit-content; max-width: 100%; overflow-x: auto; }
.markdown-body table { width: auto; min-width: 0; max-width: none; table-layout: fixed; }
.markdown-body th, .markdown-body td { box-sizing: border-box; white-space: normal; overflow-wrap: break-word; word-break: normal; }
th, td { padding: 11px 12px; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; font-size: 13px; line-height: 1.55; }
th { color: #173237; background: #e7efed; font-weight: 800; white-space: normal; }
th.baseline, td.baseline { background: var(--baseline); }
/* Make room for the research excerpts without changing the dashboard's total width. */
#dashboard .metric-cell { width: 92px; }
#dashboard .source-note-cell { width: 460px; }
#dashboard .table-wrap > table th, #dashboard .table-wrap > table td { vertical-align: middle; }
/* 横向滚动时固定公司列，避免看不出数据属于哪一行。 */
#dashboard .table-wrap > table th:first-child, #dashboard .table-wrap > table td:first-child { position: sticky; left: 0; z-index: 1; background: #fff; box-shadow: 1px 0 0 var(--line); }
#dashboard .table-wrap > table th:first-child { background: #e7efed; z-index: 2; }
.scroll-hint { color: var(--muted); font-size: 12px; margin: 0 0 8px; }
.dashboard-controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between; margin: 0 0 12px; }
.dashboard-search { flex: 1 1 220px; max-width: 320px; padding: 8px 11px; border: 1px solid var(--line-strong); border-radius: 6px; font-size: 13px; color: var(--ink); background: #fff; }
.dashboard-search:focus { outline: 2px solid rgba(13,111,104,.22); border-color: var(--teal); }
.sort-group { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.sort-label { color: var(--muted); font-size: 12px; margin-right: 2px; }
.sort-btn { padding: 6px 10px; border: 1px solid var(--line); border-radius: 6px; background: #fbfcfb; color: var(--ink); font-size: 12px; font-weight: 600; cursor: pointer; }
.sort-btn:hover { border-color: var(--teal); color: var(--teal-dark); }
.sort-btn.active { background: var(--teal); border-color: var(--teal); color: #fff; }
th.sortable { cursor: pointer; user-select: none; }
th.sortable:hover { background: #dce8e5; }
.metric-sub { display: block; margin-top: 3px; color: var(--muted); font-size: 11px; font-weight: 400; line-height: 1.2; }
.excerpt-head { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-bottom: 6px; }
.excerpt-head strong { color: var(--ink); font-size: 13px; }
.excerpt-date-chip { display: inline-block; padding: 1px 6px; border-radius: 999px; background: #edf2f0; color: #475a5e; font-size: 11px; font-weight: 600; }
.excerpt-line { margin-top: 5px; line-height: 1.55; }
.ver-tag { display: inline-block; margin-right: 5px; padding: 1px 6px; border-radius: 4px; background: #eef1f3; color: #3d4f54; font-size: 11px; font-weight: 700; vertical-align: baseline; }
.ver-tag.ver-latest { background: #e3f1ee; color: #084d49; }
.quote-strip { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; margin: 0 0 20px; padding: 14px; border: 1px solid var(--line); border-radius: 6px; background: #f8faf9; }
.quote-kpi span { display: block; color: var(--muted); font-size: 12px; margin-bottom: 4px; }
.quote-kpi strong { font-size: 16px; color: var(--ink); }
.back-link { display: inline-block; padding: 7px 12px; border: 1px solid var(--line); border-radius: 6px; background: #fbfcfb; color: var(--teal-dark); font-size: 13px; font-weight: 700; white-space: nowrap; }
.back-link:hover { border-color: var(--teal); background: #eaf4f2; }
.back-to-top { position: fixed; right: 20px; bottom: 22px; z-index: 10; padding: 9px 13px; border: 1px solid var(--line-strong); border-radius: 999px; background: rgba(16,36,38,.92); color: #fff; font-size: 13px; font-weight: 700; cursor: pointer; box-shadow: 0 6px 18px rgba(16,36,38,.22); }
.back-to-top[hidden] { display: none; }
.mobile-cards { display: none; }
.m-card { padding: 14px; border: 1px solid var(--line); border-radius: 8px; background: #fff; display: grid; gap: 10px; }
.m-card-head { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
.m-card-head a { color: var(--teal-dark); font-size: 17px; font-weight: 800; }
.m-card-head small { color: var(--muted); font-size: 12px; }
.m-card-track { color: var(--muted); font-size: 12px; margin-top: -6px; }
.m-card-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.m-kpi { padding: 8px; border-radius: 6px; background: #f7f9f8; border: 1px solid #e6ecea; }
.m-kpi span { display: block; color: var(--muted); font-size: 11px; margin-bottom: 3px; }
.m-kpi strong { font-size: 14px; color: var(--ink); }
.m-card details { border-top: 1px dashed var(--line); padding-top: 8px; font-size: 12px; color: #2d3e42; line-height: 1.6; }
.m-card summary { cursor: pointer; color: var(--teal-dark); font-weight: 700; }
th.metric-cell, td.metric-cell { text-align: center; vertical-align: middle; }
th.metric-cell { line-height: 1.25; word-break: keep-all; }
.rank-badge { display: inline-block; min-width: 68px; padding: 4px 8px; border-radius: 5px; font-weight: 800; text-align: center; line-height: 1.25; }
.rank-down-1 { background: #ffd7d2; color: #7c1f17; box-shadow: inset 0 0 0 1px #e79a92; }
.rank-down-2 { background: #ffe4c2; color: #734000; box-shadow: inset 0 0 0 1px #e7b46f; }
.rank-down-3 { background: #fff0b8; color: #604a00; box-shadow: inset 0 0 0 1px #d9bf4c; }
.rank-up-1 { background: #cfeeda; color: #07522a; box-shadow: inset 0 0 0 1px #88c99b; }
.rank-up-2 { background: #dff4df; color: #174f20; box-shadow: inset 0 0 0 1px #9bd29b; }
.rank-up-3 { background: #edf7d2; color: #405400; box-shadow: inset 0 0 0 1px #c5d77a; }
td a, .plain-company { display: block; color: var(--teal-dark); font-weight: 800; margin-bottom: 3px; }
td span { color: var(--muted); font-size: 12px; }
.weekly { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.monitor-box { padding: 16px; border: 1px solid var(--line); border-radius: 6px; background: #fbfcfb; }
.monitor-box h3 { margin: 0 0 10px; font-size: 16px; }
.monitor-box ul { margin: 0; padding-left: 18px; color: var(--muted); line-height: 1.75; }
.observation-list { display: grid; gap: 12px; }
.observation-item { padding: 12px; border: 1px solid var(--line); border-radius: 6px; background: #fff; }
.observation-item strong { display: block; color: var(--teal-dark); line-height: 1.45; margin-bottom: 6px; }
.observation-item p { margin: 0 0 8px; color: #26383c; line-height: 1.65; }
.observation-item a { color: var(--blue); font-size: 12px; overflow-wrap: anywhere; }
.observation-meta { color: var(--muted); font-size: 12px; line-height: 1.45; margin-bottom: 5px; }
.company-observation-group { display: grid; gap: 8px; margin-top: 14px; }
.company-observation-group:first-child { margin-top: 0; }
.company-observation-group h4 { margin: 0; color: #14282c; font-size: 15px; }
.article-head { align-items: start; padding-bottom: 14px; border-bottom: 1px solid var(--line); }
.article-summary { margin: 16px 0; padding: 14px; border-left: 4px solid var(--gold); background: #fff8ee; color: #4c3b25; line-height: 1.75; }
.markdown-body { color: #1b2629; line-height: 1.82; font-size: 15px; }
.markdown-body h2, .markdown-body h3, .markdown-body h4 { margin: 28px 0 12px; color: #14282c; line-height: 1.35; }
.markdown-body h2 { font-size: 22px; } .markdown-body h3 { font-size: 18px; } .markdown-body h4 { font-size: 16px; }
.markdown-body p { margin: 12px 0; }
.markdown-body blockquote { margin: 14px 0; padding: 12px 14px; border-left: 4px solid var(--teal); background: var(--shade); color: #2f4247; }
.markdown-body pre { overflow-x: auto; padding: 14px; border-radius: 6px; background: #102426; color: #e9f4f1; line-height: 1.65; font-size: 15px; }
.markdown-body code { font-family: "Consolas", "SFMono-Regular", monospace; font-size: .92em; }
.markdown-body :not(pre) > code { padding: 2px 5px; border-radius: 4px; background: #edf1ef; color: #284144; }
.markdown-body ul, .markdown-body ol { padding-left: 22px; }
.mobile-bar { display: none; position: sticky; top: 0; z-index: 5; padding: 10px 12px 12px; background: #102426; color: #fff; border-bottom: 1px solid #0b1b1d; box-shadow: 0 8px 22px rgba(16,36,38,.16); }
.mobile-top { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.mobile-top strong { min-width: 0; font-size: 18px; line-height: 1.35; }
.mobile-menu-button { flex: 0 0 auto; min-height: 38px; padding: 0 13px; border-radius: 6px; border: 1px solid rgba(255,255,255,.25); background: #173438; color: #fff; font-size: 14px; font-weight: 700; }
.mobile-quick { display: flex; gap: 8px; overflow-x: auto; padding-top: 10px; scrollbar-width: none; }
.mobile-quick::-webkit-scrollbar { display: none; }
.mobile-chip { flex: 0 0 auto; min-height: 36px; padding: 7px 12px; border-radius: 999px; border: 1px solid rgba(255,255,255,.18); color: #e9f4f1; background: rgba(255,255,255,.07); font-size: 14px; font-weight: 700; }
.mobile-chip.active { background: #e9f4f1; color: #103034; }
.mobile-menu[hidden] { display: none; }
.mobile-menu { margin-top: 10px; max-height: calc(100vh - 140px); overflow: auto; padding: 12px; border-radius: 8px; border: 1px solid rgba(255,255,255,.18); background: #f8faf8; color: var(--ink); box-shadow: 0 18px 38px rgba(0,0,0,.26); }
.mobile-menu-title { margin: 0 0 10px; color: #526166; font-size: 12px; font-weight: 800; letter-spacing: 0; }
.mobile-menu-grid, .mobile-company-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.mobile-menu-link { display: grid; gap: 2px; min-height: 48px; align-content: center; padding: 9px 10px; border-radius: 6px; border: 1px solid var(--line); background: #fff; color: #183236; font-size: 14px; font-weight: 800; }
.mobile-menu-link small { color: #5b6b70; font-size: 11px; font-weight: 500; line-height: 1.35; }
.mobile-menu-link.active { border-color: var(--teal); background: #eaf4f2; color: var(--teal-dark); }
.mobile-menu-section { margin: 14px 0 8px; color: #526166; font-size: 12px; font-weight: 800; }
@media (max-width: 1080px) {
  .app { grid-template-columns: 240px minmax(0, 1fr); }
  .content { padding: 22px; }
  .hero { grid-template-columns: 1fr; }
  .company-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 760px) {
  .app { display: block; }
  .sidebar { display: none; }
  .mobile-bar { display: block; }
  .content { padding: 16px 12px 40px; }
  section, .research-article, .hero { padding: 18px 14px; border-radius: 6px; }
  h1 { font-size: 26px; }
  h2 { font-size: 21px; }
  .hero-metrics, .weekly, .company-grid { grid-template-columns: 1fr; }
  .section-head, .article-head { display: grid; }
  #dashboard .table-wrap, #dashboard .scroll-hint { display: none; }
  .mobile-cards { display: grid; gap: 12px; }
  .markdown-body table { min-width: 0; width: 100%; }
}
"""


def render(companies: list[dict], dashboard_companies: list[dict]) -> str:
    market_data = apply_market_data(dashboard_companies)
    annotate_dashboard_ranks(dashboard_companies)
    quote_day = quote_day_label(dashboard_companies)
    market_note = "当前市值暂等于起点市值。接入行情快照后，这里会显示抓取时间、来源与校验结果。"
    if market_data:
        compact_validation = summarize_validation(market_data)
        market_note = (
            f"行情日：<strong id=\"quoteDate\" data-quote-date=\"{html.escape(quote_date_iso(dashboard_companies))}\">"
            f"{html.escape(quote_date_iso(dashboard_companies))}</strong>｜"
            f"快照生成：{html.escape(market_data.get('updated_at', ''))}｜"
            f"主源：腾讯行情｜"
            f"校验：{compact_validation}"
            f'<span class="stale-warning" id="staleWarning" hidden></span>'
        )
    nav_main = "\n".join(
        [
            '<a class="nav-main" href="#home" data-target="home">README 首页</a>',
            '<a class="nav-main" href="#dashboard" data-target="dashboard">公司池仪表盘</a>',
        ]
    )
    nav_companies = "\n".join(
        f'<a href="#{c["id"]}" class="nav-company" data-target="{c["id"]}"><span>{c["name"]}</span><small>{c["track"]}</small></a>'
        for c in companies
    )
    mobile_main = "\n".join(
        [
            '<a class="mobile-chip" href="#home" data-target="home">首页</a>',
            '<a class="mobile-chip" href="#dashboard" data-target="dashboard">仪表盘</a>',
        ]
    )
    mobile_menu_main = "\n".join(
        [
            '<a class="mobile-menu-link" href="#home" data-target="home">README 首页</a>',
            '<a class="mobile-menu-link" href="#dashboard" data-target="dashboard">公司池仪表盘</a>',
        ]
    )
    mobile_companies = "\n".join(
        f'<a class="mobile-menu-link" href="#{c["id"]}" data-target="{c["id"]}">{c["name"]}<small>{c["track"]}</small></a>'
        for c in companies
    )
    cards = "\n".join(
        f"""
        <a class="company-card" href="#{c['id']}" data-target="{c['id']}">
          <span class="card-kicker">{c['code']}</span>
          <strong>{c['name']}</strong>
          <span>{c['track']}</span>
          <em>起点市值 {cap(c['start_market_cap'])}</em>
        </a>
        """.strip()
        for c in companies
    )
    def drawdown_cell(c: dict) -> str:
        badge = ranked_metric(c.get("drawdown_from_recent_high", "-"), "down", c.get("drawdown_rank"))
        hi = c.get("recent_high_price")
        hi_date = c.get("recent_high_date", "")
        if hi:
            tip = html.escape(f"近 2 个月日线最高价 {hi:.2f} 元（{hi_date}）")
            short_date = hi_date[5:].replace("-", "/") if len(hi_date) >= 10 else ""
            sub = f'<small class="metric-sub" title="{tip}">高点 {hi:.1f}{" · " + short_date if short_date else ""}</small>'
            return f'<div title="{tip}">{badge}{sub}</div>'
        return badge

    rows = "\n".join(
        f"""
        <tr data-index="{idx}" data-search="{html.escape((c['name'] + ' ' + c['code'] + ' ' + c['track']).lower())}"
            data-price="{float(c.get('current_price', c['start_price'])):.4f}"
            data-cap="{float(c['current_market_cap']):.4f}"
            data-change="{pct_number(c.get('change_from_start')) or 0:.4f}"
            data-drawdown="{pct_number(c.get('drawdown_from_recent_high')) or 0:.4f}"
            data-targetcap="{float(c['year_end_market_cap']):.4f}"
            data-space="{pct_number(c.get('space')) or 0:.4f}"
            data-score="{float(c.get('recommendation_score', 0)):.2f}">
          <td>{dashboard_company_cell(c)}</td>
          <td>{c['track']}</td>
          <td class="baseline metric-cell">{price(c['start_price'])}</td>
          <td class="baseline metric-cell">{cap(c['start_market_cap'])}</td>
          <td class="metric-cell">{price(c.get('current_price', c['start_price']))}</td>
          <td class="metric-cell">{cap(c['current_market_cap'])}</td>
          <td class="metric-cell">{c['change_from_start']}</td>
          <td class="metric-cell">{drawdown_cell(c)}</td>
          <td class="metric-cell">{cap(c['year_end_market_cap'])}</td>
          <td class="metric-cell">{ranked_metric(c['space'], 'up', c.get('upside_rank'))}</td>
          <td class="source-note-cell">{format_source_note(c['source_note'], c['recommendation_score'])}</td>
        </tr>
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
            <div class="m-kpi"><span>距 2 月高点</span><strong>{ranked_metric(c.get('drawdown_from_recent_high', '-'), 'down', c.get('drawdown_rank'))}</strong></div>
            <div class="m-kpi"><span>26 年底合理</span><strong>{cap(c['year_end_market_cap'])}</strong></div>
            <div class="m-kpi"><span>至年底空间</span><strong>{ranked_metric(c['space'], 'up', c.get('upside_rank'))}</strong></div>
          </div>
          <details>
            <summary>查看研报摘录（07/17 起点 {price(c['start_price'])} 元 / {cap(c['start_market_cap'])}）</summary>
            <div style="margin-top:6px;">{format_source_note(c['source_note'], c['recommendation_score'])}</div>
          </details>
        </div>
        """.strip()
        for idx, c in enumerate(dashboard_companies)
    )
    company_views = "\n".join(
        f"""
        <article class="view research-article" id="{c['id']}">
          <div class="article-head">
            <div>
              <p class="eyebrow">{c['code']} · {c['track']}</p>
              <h1>{c['name']}</h1>
            </div>
            <a class="back-link" href="#dashboard" data-target="dashboard">← 返回仪表盘</a>
          </div>
          <div class="quote-strip">
            <div class="quote-kpi"><span>{quote_day} 收盘价</span><strong>{price(c.get('current_price', c['start_price']))} 元</strong></div>
            <div class="quote-kpi"><span>{quote_day} 市值</span><strong>{cap(c['current_market_cap'])}</strong></div>
            <div class="quote-kpi"><span>距 07/17 变化</span><strong>{html.escape(c['change_from_start'])}</strong></div>
            <div class="quote-kpi"><span>距近 2 月高点</span><strong>{html.escape(str(c.get('drawdown_from_recent_high', '-')))}</strong></div>
            <div class="quote-kpi"><span>26 年底合理市值</span><strong>{cap(c['year_end_market_cap'])}</strong></div>
            <div class="quote-kpi"><span>目前至年底空间</span><strong>{html.escape(c['space'])}</strong></div>
            <div class="quote-kpi"><span>本期推荐指数</span><strong>{float(c['recommendation_score']):.1f}</strong></div>
          </div>
          <div class="markdown-body">{c['content']}</div>
        </article>
        """.strip()
        for c in companies
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{SITE_TITLE}</title>
  <meta name="description" content="个人研究用 A 股公司跟踪：公司池市值仪表盘与驱动因素研读，不构成投资建议。">
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230d6f68'/%3E%3Cpath d='M6 22l6-7 5 4 9-10' stroke='white' stroke-width='3' fill='none' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E">
  <style>{base_css()}</style>
</head>
<body>
  <div class="mobile-bar">
    <div class="mobile-top">
      <strong>{SITE_TITLE}</strong>
      <button class="mobile-menu-button" id="mobileMenuButton" type="button" aria-expanded="false" aria-controls="mobileMenu">目录</button>
    </div>
    <nav class="mobile-quick" aria-label="常用入口">
      {mobile_main}
    </nav>
    <div class="mobile-menu" id="mobileMenu" hidden>
      <p class="mobile-menu-title">页面入口</p>
      <div class="mobile-menu-grid">{mobile_menu_main}</div>
      <div class="mobile-menu-section">公司资料</div>
      <div class="mobile-company-grid">{mobile_companies}</div>
    </div>
  </div>
  <div class="app">
    <aside class="sidebar">
      <div class="brand">
        <strong>{SITE_TITLE}</strong>
        <span>个人研究跟踪 · 工作日收盘自动更新</span>
      </div>
      {nav_main}
      <div class="nav-section-title">公司资料</div>
      {nav_companies}
    </aside>
    <main class="content">
      <div class="view" id="home">
        <header class="hero">
          <div>
            <p class="eyebrow">README · 研究说明</p>
            <h1>{SITE_TITLE}</h1>
            <p>本页面以吴梓豪「半导体大佬的会议室」2026H2 A+H 股投资建议图片为原始观察池，并接入 {len(companies)} 家公司的个人研读资料。页面用途是长期理解公司、跟踪产业变化与记录市值相对起点的变化，不构成买卖建议。</p>
          </div>
          <div class="hero-metrics">
            <div class="metric"><span>已接入资料</span><strong>{len(companies)} 家公司</strong></div>
            <div class="metric"><span>最新行情日</span><strong>{html.escape(quote_date_iso(dashboard_companies) or '待更新')}</strong></div>
            <div class="metric"><span>更新节奏</span><strong>工作日收盘</strong></div>
            <div class="metric"><span>页面结构</span><strong>单文件切换</strong></div>
          </div>
        </header>
        <section>
          <div class="section-head">
            <div>
              <p class="eyebrow">Market Structure</p>
              <h2>AI 市场中的资金机制观察</h2>
              <p>当前 AI 驱动的牛市并非纯粹由基本面支撑，而是由动量交易（Momentum Trading）自我强化机制推动。当市场上涨过度集中于少数龙头（如美股“七姐妹”、韩国三星/海力士）时，一旦基本面出现裂缝，动量反转将触发<strong>连锁式去杠杆</strong>，导致踩踏式下跌。韩国市场因结构更脆弱，风险高于美国。</p>
              <p>每一轮大行情都需要一个真实的基本面方向。没有 AI 产业趋势，就不会有最早的一批买家；没有利润和资本开支的兑现，趋势也不可能维持这么久。牛市里，基本面负责点火，资金结构决定火势。消息制造第一批买家，业绩排名、基准压力和产品规则制造后面的买家。下跌时也是一样：消息制造第一批卖家，趋势、波动率、融资和赎回制造后面的卖家。所以动量把牛市推高后，也必然会把下跌变成踩踏，这是机制决定的。</p>
              <p>虽然吴梓豪大佬的逻辑扎实，AI 依然是未来，但股市里的 AI，需要一百分的谨慎。</p>
            </div>
          </div>
        </section>
        <section>
          <div class="section-head">
            <div>
              <p class="eyebrow">Company Pool</p>
              <h2>{len(companies)} 家公司资料入口</h2>
              <p>点击公司卡片会在当前 HTML 中切换到对应公司资料，不跳到新网页，也不会滚动到长页面下方。</p>
            </div>
          </div>
          <div class="company-grid">{cards}</div>
        </section>
      </div>

      <section class="view" id="dashboard">
        <div class="section-head">
          <div>
            <p class="eyebrow">Dashboard</p>
            <h1>公司池市值跟踪仪表盘</h1>
            <p>所有公司均以 2026-07-17 为起点。灰色列为 07/17 起点数据；行情日收盘价和市值来自行情快照，每个交易日收盘后自动更新并记录「距起点变化」「距最高点下跌幅度」和「距 2026 年底合理市值空间」。</p>
            <p>{market_note}</p>
          </div>
        </div>
        <div class="dashboard-controls">
          <input class="dashboard-search" id="dashboardSearch" type="search" placeholder="筛选公司 / 代码 / 赛道（如 PCB、光通信）...">
          <div class="sort-group" id="sortGroup">
            <span class="sort-label">排序：</span>
            <button class="sort-btn active" type="button" data-sort="index" data-dir="asc">默认</button>
            <button class="sort-btn" type="button" data-sort="score" data-dir="desc">推荐指数</button>
            <button class="sort-btn" type="button" data-sort="space" data-dir="desc">年底空间</button>
            <button class="sort-btn" type="button" data-sort="change" data-dir="desc">距起点变化</button>
            <button class="sort-btn" type="button" data-sort="drawdown" data-dir="asc">回撤幅度</button>
            <button class="sort-btn" type="button" data-sort="cap" data-dir="desc">最新市值</button>
          </div>
        </div>
        <p class="scroll-hint">表格较宽，可左右滑动查看全部列（公司列已固定）；点击数字列标题也可切换排序。股价单位：元；市值单位：亿元（A 股口径，长飞光纤取 601869.SH）。</p>
        <div class="table-wrap">
          <table id="dashboardTable">
            <thead>
              <tr>
                <th style="width:140px;">公司</th>
                <th style="width:150px;">强相关方向</th>
                <th class="baseline metric-cell">07/17<br>股价</th>
                <th class="baseline metric-cell">07/17<br>市值</th>
                <th class="metric-cell sortable" data-sort="price">{quote_day}<br>收盘价</th>
                <th class="metric-cell sortable" data-sort="cap">{quote_day}<br>市值</th>
                <th class="metric-cell sortable" data-sort="change">距起点<br>变化</th>
                <th class="metric-cell sortable" data-sort="drawdown">距最高点<br>下跌幅度</th>
                <th class="metric-cell sortable" data-sort="targetcap">26 年底<br>合理市值</th>
                <th class="metric-cell sortable" data-sort="space">目前至<br>年底空间</th>
                <th class="source-note-cell sortable" data-sort="score">图片说明摘录（按推荐指数）</th>
              </tr>
            </thead>
            <tbody id="dashboardBody">{rows}</tbody>
          </table>
        </div>
        <div class="mobile-cards" id="mobileCards">{mobile_cards}</div>
        <p class="note">「距最高点下跌幅度」按最近 2 个月日线最高股价计算（副行显示该高点价与日期）；「合理市值」取自 09.07 评分表的「26年底合理市值/亿」；右侧摘录中提及的价格区间均为对应日期标签时的历史观点，不代表当前收盘价下的买卖建议。徽章说明：绿色为「目前至年底空间」前 3 名，红/橙/黄为「距近 2 月高点回撤幅度」最深前 3 名。</p>
      </section>

      {company_views}
    </main>
  </div>
  <button class="back-to-top" id="backToTop" type="button" hidden>↑ 顶部</button>
  <script>
    const views = Array.from(document.querySelectorAll(".view"));
    const navLinks = Array.from(document.querySelectorAll("[data-target]"));
    const mobileMenuButton = document.getElementById("mobileMenuButton");
    const mobileMenu = document.getElementById("mobileMenu");
    const validIds = new Set(views.map((view) => view.id));

    function activate(id) {{
      const target = validIds.has(id) ? id : "home";
      views.forEach((view) => view.classList.toggle("active", view.id === target));
      navLinks.forEach((link) => link.classList.toggle("active", link.dataset.target === target));
      if (mobileMenu && mobileMenuButton) {{
        mobileMenu.hidden = true;
        mobileMenuButton.setAttribute("aria-expanded", "false");
      }}
      document.querySelector(".content").scrollTop = 0;
      window.scrollTo(0, 0);
    }}

    window.addEventListener("hashchange", () => activate(location.hash.slice(1)));
    if (mobileMenuButton && mobileMenu) {{
      mobileMenuButton.addEventListener("click", () => {{
        const opening = mobileMenu.hidden;
        mobileMenu.hidden = !opening;
        mobileMenuButton.setAttribute("aria-expanded", String(opening));
      }});
    }}
    activate(location.hash.slice(1));

    // 行情新鲜度提示：行情日落后北京时间“最近应有收盘的工作日”超过 1 个工作日时提示（节假日可能误报）。
    (function () {{
      const el = document.getElementById("quoteDate");
      const warn = document.getElementById("staleWarning");
      if (!el || !warn || !el.dataset.quoteDate) return;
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
        warn.textContent = `｜⚠ 行情已落后 ${{lag}} 个工作日，自动更新可能异常（节假日可忽略）`;
      }}
    }})();

    // 仪表盘搜索与排序（同时作用于桌面表格和移动端卡片）
    (function () {{
      const tbody = document.getElementById("dashboardBody");
      const mcards = document.getElementById("mobileCards");
      const searchInput = document.getElementById("dashboardSearch");
      const sortBtns = Array.from(document.querySelectorAll(".sort-btn"));
      const sortThs = Array.from(document.querySelectorAll("th.sortable"));
      if (!tbody || !mcards) return;
      let currentKey = "index";
      let currentDir = "asc";

      function applySort(key, dir) {{
        currentKey = key;
        currentDir = dir;
        const factor = dir === "asc" ? 1 : -1;
        [tbody, mcards].forEach((container) => {{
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
        [tbody, mcards].forEach((container) => {{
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
    }})();

    // 返回顶部按钮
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
