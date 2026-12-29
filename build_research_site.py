from __future__ import annotations

import html
import os
import re
import shutil
from pathlib import Path


if os.environ.get("TRACKER_PROJECT_DIR"):
    PROJECT_DIR = Path(os.environ["TRACKER_PROJECT_DIR"]).resolve()
else:
    PROJECT_DIR = Path(__file__).resolve().parent

ROOT = PROJECT_DIR
OUTPUTS = PROJECT_DIR
DEST = PROJECT_DIR
IMAGE_SOURCE = PROJECT_DIR / ".source" / "wuzixiao-2026h2-a-h.png"
if not IMAGE_SOURCE.exists():
    IMAGE_SOURCE = Path(r"C:\Users\ANNETT~1\AppData\Local\Temp\codex-clipboard-641a3170-183c-472d-b4fc-47f27064791a.png")
IMAGE_NAME = "wuzixiao-2026h2-a-h.png"
SITE_TITLE = "2026 H2 吴梓豪A股公司追踪"

COMPANIES = [
    ("frd", "飞荣达", "300602.SZ", "散热 / 液冷 / 电磁屏蔽", "36.61", 214.7, 165.2, "40.4%", "华为手机散热与下半年业绩增长相关。三更：热管理为占比4成的主要业务部门，其中消费电子占58%，华为手机的VC均热板跟微型热管以及PC风扇及微泵液冷，剩下30%是通信＋服务器散热，主要是TIM导热垫片等。8月份建议9月MATE90上市或有一番炒作，但三折叠上市确定没有采用主动散热，布局结束直接出清，其实业绩非常不错真有35以下低点也可以布局，热管理是趋势。四更：Q3业绩完全停滞，收入与利润完全持平，没有增长。这波下跌后估值不高，但也没啥看点。", PROJECT_DIR / "1.飞荣达_驱动因素分析_2026年.md"),
    ("yofc", "长飞光纤", "601869.SH / 06869.HK", "光纤光缆 / 光通信材料", "361", 2993, 1906.5, "38.3%", "一更：27 年利润超百亿为核心观察点，PE 区间来自原图。二更：业绩长期高增长，27/28年竞争对手扩产太多竞争加大，业绩高增长但利润承压。S+C+L宽波段以及低串扰有优势，技术领先明显。29年6.4T CPO成为主流，NRZ为标准，SDM多芯 + G.654.E是长飞优势，将继续保持高增长，260以下可接。三更：业绩长期高增长，27下半年/28年竞争对手扩产太多竞争加大，业绩高增长但利润承压。S+C+L宽波段以及低串扰有优势，技术领先明显，利润影响将比竞争对手小。29年6.4T CPO成为主流，NRZ为标准，SDM多芯＋G.654.E是长飞优势，将继续保持高增长，8月建议260以下可接，后出现255价格，判断精准，目前弹性空间减少。四更：Q3业绩继续超高增长，27下半年/28年竞争对手扩产竞争加大，业绩高增长但利润承压。S+C+L宽波段、低串扰以及保偏长飞均有技术优势，目前高增长的硅光用保偏高增长，未来CPO以NRZ为标准，SDM多芯＋G.654.E同样是长飞优势，受低端大扩产影响较小，250以下可建仓。五更：Q4收入持平或微跌，27下半年竞争对手扩产竞争加大，27收入增长40%+但利润承压。S+C+L宽波段、低串扰以及保偏长飞均有技术优势，目前高增长的硅光用保偏高增长，北美CSP份额不高，未来CPO以NRZ为标准，SDM多芯＋G.654.E有望打入北美市场继续保持增长，近期整个光互联非常弱，可逢低布局但要严格控制低仓位。", PROJECT_DIR / "2.长飞光纤_驱动因素分析_2026年.md"),
    ("shkj", "胜宏科技", "300476.SZ", "AI PCB", "241.5", 2373, 1127, "30.5%", "一更：计算机板与明年 Rubin Ultra 正交背板为观察重点。二更：英伟达OAM/UBB/加速卡等仅次于Ibiden，全球二供，大陆唯一，且高于台厂。M9正交背板落后沪电与台厂，AI交换机PCB落后于沪电，180下找低点。三更：英伟达OAM/UBB/加速卡等仅次于Ibiden，全球二供，大陆唯一，高于台厂。M9正交背板落后沪电与台厂，AI交换机PCB落后于沪电，8月建议180下找低位非常精准。2Q业绩因产品交接非常一般，3Q Rubin开始出货，业绩将恢复增长，4Q会回到之前高增长水平，建议200左右找买点。四更：Q3收入增长一般，三个季度扣非几乎没增长，Blackwell正在收尾阶段影响业绩，4Q Rubin开始出货业绩将恢复增长，市场地位整体弱于沪电。五更：4Q Rubin开始出货，业绩将恢复增长、从低增长谷底往上，M9正交背板落后沪电与台厂，AI交换机PCB落后于沪电，27年收入增长30%+，台企可能扩大份额。", PROJECT_DIR / "3.胜宏科技_驱动因素分析_2026年.md"),
    ("dsjm", "东山精密", "002384.SZ", "PCB / 光模块相关", "241.9", 4431, 1387.5, "26.6%", "一更：索尔思已占业务大头，估值相对合理为原图表述。二更：低估值的光模块 + 高估值的光源概念，索尔思已占业务大头，但以光模块为业务增长点，后续必须继续提升光源技术，让市场归类为LITE或COHR，而非归类为光模块，未来业务增长高，明确的国内AI光互联龙头，170以下找低位接。三更：低估值的光模块＋高估值的光源概念，索尔思已占东山业务大头，但以光模块为业务增长点，后续必须继续提升光源技术，走LITE或COHR的模式，而非一直以光模块为主，未来三年业务明确增长高，收入年增50%+，行业地位明确的国内AI光互联龙头，8月上一版建议170以下找低位接非常精准，目前建议185以下找买点。四更：Q3业绩继续高增长，有光模块＋PCB叠加作用，索尔思占东山主要业务2成，以光模块为业务增长点而非光源，未来三年索尔思收入复合年增50%+；PCB占总业务45%（硬板4成属AI相关有高增量），但传统PCB软板及精密组件占总收入5成以上会拖累长期业绩增长率。五更：Q4业绩持续增长，有光模块＋PCB叠加作用，索尔思占东山业务2成，光模块27年收入年增50%+，但受市场看空光模块影响估值一直向下；PCB占总业务45%（硬板4成属AI相关），传统软板及精密组件拖累长期增长率，股价涨跌基本根据光模块来。", PROJECT_DIR / "4.东山精密_驱动因素分析_2026年.md"),
    ("rockchip", "瑞芯微", "603893.SH", "端侧 AI / 嵌入式 SoC", "192", 815, 900, "14.8%", "三更：AI端侧题材逐渐成熟，应用扩大，未来三年业绩增长30%+；不在AI大算力主线题材上，估值稍有压制，170以下可逢低布局，静待端侧题材发酵。四更：AI端侧题材逐渐成熟，应用扩大，未来三年业绩复合增长30%+；不在AI大算力主线题材上，估值稍有压制，150以下可逢低布局，静待端侧题材发酵。五更：BIS新规海外先进制程审查，对26Q4业绩影响不大，27Q1或有小幅度影响，27年收入年增35%，继续高增长，估值相对合理，不高不低。", PROJECT_DIR / "18.瑞芯微_驱动因素分析_2026年.md"),
    ("hudian", "沪电股份", "002463.SZ", "AI PCB", "127", 2459, 1487.5, "27.1%", "一更：27 年增幅会高于 26 年为原图观察要点。二更：M9正交背板与Ibiden为全球双Tier1，但kyber可能微幅delay。AI交换机全球第一。27年业绩与利润增长会好于胜宏，95以下找低位建仓。三更：M9正交背板与Ibiden为全球双Tier1，但kyber可能微幅delay。AI交换机PCB全球第一，超节点将带动增长。27年业绩与利润增长会好于胜宏，8月建议95以下找低位建仓，刚好出现94的最低价格，目前调整为120以下皆可布局。四更：Q3业绩增幅大超预期，M9正交背板主供（kyber可能微幅delay），AI交换机PCB全球第一，超节点将带动增长，整体产品线布局最符合目前AI主线。27年业绩与利润增长幅度会好于其他PCB厂，经过这波下跌，市值有不错的投资空间。五更：Q4业绩持续增长但增幅放缓，M9正交背板主供（kyber可能delay），AI交换机PCB全球第一，超节点将带动增长，A股PCB中产品线布局最符合目前AI主线。27年业绩与利润增长40%+高于其他PCB厂，目前价格可逢低布局但一定要低仓位，27Q1整体市况可能持续低迷，2月以后海外大厂陆续公布业绩之后全球含大A才有较好机会。", PROJECT_DIR / "6.沪电股份_驱动因素分析_2026年.md"),
    ("innolight", "中际旭创", "300308.SZ", "高速光模块", "979", 10900, 4712.5, "14.6%", "一更：CPO 渗透率与 26-27 年业绩增长是核心跟踪变量。二更：受CPO渗透率影响压制PE，越往后越低，但是业绩实打实超高增长，即便PE逐渐下降也能靠利润往上顶市值。27年PE下降至20倍也能有1.5万亿市值，如果某阶段有热点还能更高，850以下找低点布局，2q业绩发布应有激励。三更：受CPO渗透率以及FCC禁令影响压制PE，越往后越低，但是业绩实打实超高增长，即便PE逐渐下降也能靠利润往上顶市值，27年PE腰斩至20倍也能有1.3万亿市值，如果某阶段有热点还能更高，8月份投资建议850以下找低点布局非常精准低点793，目前光模块题材被压制，3Q消化利空，4Q业绩发布应该都会有激励。四更：Q3业绩持续高增长没有任何减缓，但市场对光模块认知可能已改变不会再给高估值，Q4业绩继续大好但后续操作难度高。五更：Q4业绩持续高增长，叠加全球对28年AI资本支出悲观、27年底砍单情况，27年收入增超50%但毛利率因降价下滑、利润可能低于500亿，合理PE下调至10~15，逢低布局等2月海外AI业绩公布后再看。", PROJECT_DIR / "7.中际旭创_驱动因素分析_2026年.md"),
    ("gigadevice", "兆易创新", "603986.SH", "存储 / MCU", "463", 3250, 1350, "14.5%", "一更：下半年存储可能出现高点，年底 PE 是否调整为观察点。二更：长鑫上市后，兆易地位下降，预计有一波抛压，未来营收持续看好，350以下找低位接。三更：8月建议已说明，长鑫上市后，兆易地位下降，预计有一波抛压，未来营收持续看好，8月建议350以下找低位接，年底明年初存储上涨或能有带动。但如果存储有出现行情，投资存储的资金更喜欢长鑫，兆易后续承接点位可能得保守。四更：买存储必然买原厂不会买设计公司，趋势已经不在，虽然估值很低但也没必要看了。五更：目前存储价格松动，建议本季度全面避开存储，27年收入与利润可能只有10~20%增幅。", PROJECT_DIR / "8.兆易创新_驱动因素分析_2026年.md"),
    ("weice", "伟测科技", "688372.SH", "封装测试", "120.73", 204.0, 153.45, "7%", "一更：对标台湾京元电，看好国内AI芯片测试，100以下找低位接。三更：对标台湾京元电，未来看好国内AI芯片测试，先进封装领域最优标的，110以下找低位接。四更：Q3业绩增幅持平低于市场预期，股价叠加业绩一般跟大盘下跌，长期趋势没变，对标台湾京元电、国内AI芯片测试龙头，业绩对标国产AI芯片出货，Q4业绩增幅也一般，明年Q1恢复增长。五更：国内AI芯片测试龙头，业绩对标国产AI芯片出货，Q3业绩增幅一般、Q4也不会太亮眼，业绩得看27年，收入增长35%+（比26年50%稍低），目前估值合理。", PROJECT_DIR / "9.伟测科技_驱动因素分析_2026年.md"),
    ("lianxun", "联讯仪器", "688808.SH", "封测设备", "1586.42", 1628.7, 1120, "-18%", "示波器与高速误码分析仪在1.6T光通讯有不错竞争力，未来持续高增长，1600以下可建仓。三更：示波器与高速误码分析仪在1.6T光通讯有不错竞争力，未来持续高增长，8月投资建议1600以下可建仓，现涨到2656已经偏高，不过属于高技术竞争力标的能有溢价。四更：Q3业绩继续超高增长，经过10月下跌来到非常不错的价格，800以下可建仓，封测设备首推。五更：Q4业绩可能环比下滑，整体股价跟随光模块一直偏弱势，2027年挑战百亿营收、净利润率超50%，目前估值合理，可逢低布局。", PROJECT_DIR / "10.联讯仪器_驱动因素分析_2026年.md"),
    ("unisplendour", "紫光股份", "000938.SZ", "芯片设计 / 服务器 / 交换机", "35.13", 1004.7, 682.5, "-6%", "新华三在服务器跟交换机发挥作用，尤其是高速数据中心交换机。三更：新华三已占据集团收入近8成，新华三在服务器跟交换机有非常高的增长，高速数据中心交换机在超节点也将有不少贡献。四更：新华三已占据集团收入近8成，在服务器跟交换机有非常高的增长，高速数据中心交换机在超节点也将有不少贡献，Q3/Q4国内AI芯片以及数据中心销售增长一般，27年恢复增长。五更：新华三已占据集团收入近8成，高速数据中心交换机在超节点开始贡献业绩，Q3/Q4国内AI芯片以及数据中心销售增长一般，毛利率长期向下，27年收入增长30%+。", PROJECT_DIR / "11.紫光股份_驱动因素分析_2026年.md"),
    ("eoptolink", "长芯博创", "300548.SZ", "光器件", "166.21", 490.0, 304.2, "-10%", "高密度MPO避开太辰光与仕佳，AOC有源光缆谷歌三供，这两年靠这两块支撑增长，6.4T以后MCF-FAU有新增量，走小而精技术路线。三更：高密度MPO避开太辰光与仕佳，AOC有源光缆谷歌三供，这两年靠这两块支撑增长，6.4T以后MCF-FAU有新增量，走小而精技术路线，180以下找低位可适当布局。四更：Q3继续高增长，未来三年复合增长35%+。五更：Q4收入环比继续增长，高密度MPO避开太辰光与仕佳，AOC有源光缆是谷歌三供，6.4T以后MCF-FAU有新增量，走小而精技术路线，未来三年复合增长35%+。", PROJECT_DIR / "12.长芯博创_驱动因素分析_2026年.md"),
    ("sanhuan", "三环集团", "300408.SZ", "被动元件 / MLCC / 陶瓷件", "99.01", 1968.2, 1232, "0%", "细分领域突出。第一业务为MLCC(37%)，专攻高压高容大尺寸，受惠AI服务器，高端MLCC由日韩台掌控，三环主攻国内AI服务器。通信器件陶瓷插芯全球第一梯队，真正拳头产品，营收占比29%，受惠AI光通信。半导体陶瓷件占22%也不错。未来稳步高增长，明确度高。100以下找低点建仓。三更：细分领域突出。第一业务为MLCC(37%)，专攻高压高容大尺寸，受惠AI服务器；通信器件陶瓷插芯全球第一梯队，营收占比29%，受惠AI光通信；半导体陶瓷件占22%也不错。未来稳步高增长，明确度高。8月建议100以下找低点建仓非常精准，目前维持该建议价格。四更：Q3业绩持续高增长，细分领域突出，MLCC(37%)受惠AI服务器、陶瓷插芯(29%)受惠AI光通信、半导体陶瓷件(22%)稳健，27年维持景气向上，28年增长持平但维持在高档。五更：Q4环比持平，收入微涨、利润微跌，主要是消费级MLCC价格出现松动开始下跌。MLCC(37%)、通信陶瓷插芯(29%)、半导体陶瓷件(22%)基本盘稳健，27年收入年增50%、28年30%，目前股价破底，50以下可逢低布局。", PROJECT_DIR / "13.三环集团_驱动因素分析_2026年.md"),
]

# Newly selected dashboard companies with dedicated research pages.
COMPANIES += [
    ("shengyi", "生益科技", "600183.SH", "覆铜板 / 高端 CCL", "132.29", 3213.33, 1500, "9.9%", "三更：高端CCL国内一哥，通用FR4占业务大头，因全球紧缺通用型也涨价，叠加利润增量，通用型基本盘增量未来会放缓。M8/M9高端产品为后续新增量，高端26将占集团营收22%，子公司生益电子PCB业务高增长，目前占集团收入18%，基数小增长高，专攻高端，小而精，但技术能力与各大巨头有点差距。类ABF膜属于远期题材，不纳入估值预期。四更：Q3业绩超预期，高端CCL国内一哥，市场地位仅次于台光，M8/M9高端产品为后续新增量（高端26年将占集团营收22%），子公司生益电子PCB占集团收入18%，经过这轮下跌，目前股价有不错投资空间。五更：Q4业绩持续增长但消费级疲弱、增幅减弱，覆铜板涨价周期中消费级已提前见顶，后续看AI高端产品。CCL国内一哥，市场地位仅次于台光与韩厂，M8/M9高端产品为新增量，这波下跌比其他PCB更深，已跌破前波低点，估值成为PCB最低，可逢低布局。", PROJECT_DIR / "14.生益科技_驱动因素分析_2026年.md"),
    ("siruipu", "思瑞浦", "688536.SH", "模拟芯片 / PMIC", "242.08", 334.25, 303.6, "18.1%", "三更：信号链模拟赶上光模块大好，1.6T方案跟ADI/TI竞争较难，但有很大市场。PMIC业务稳增。其独立AFE在NPO时代有不小的市场空间，未来两年收入增幅在50%+。四更：Q3高增速继续维持，信号链模拟赶上光模块大好，PMIC业务稳增，独立AFE在NPO时代有不小的市场空间，未来两年收入增幅在50%+。五更：Q4业绩环比小幅度增长，27年继续高增长、收入年增50%，信号链模拟因光模块继续高增长，PMIC业务可能受消费级电子小幅度影响；独立AFE在NPO时代有不小空间，27/28年收入复合增长40%+。受光模块股价不振及圣邦Q4业绩可能下滑影响股价表现不佳，180以下可逢低布局。", PROJECT_DIR / "15.思瑞浦_驱动因素分析_2026年.md"),
    ("shennan", "深南电路", "002916.SZ", "AI PCB / ABF", "334.0", 2275.09, 1260, "2.7%", "三更：国内mSAP光模块PCB一哥，仅次于全球第一梯队的欣兴、健鼎、南亚科；国内第一梯队，高于方正、兴森、景旺。ABF出货比兴森大，但以16层下为主；国内ABF出货一哥，兴森走更高阶市场预期高、放量较慢，深南走低层数目前已开始放量。四更：Q3收入与利润维持高增长，国内mSAP光模块PCB一哥、国内ABF出货一哥（以16层下为主，低层数已开始放量）。五更：Q4收入与利润微幅增长，国内mSAP光模块PCB一哥，仅次于全球第一梯队的欣兴、健鼎，ABF出货比兴森大但以16层下为主、低层数目前已开始放量。消费级PCB目前价格已开始下跌。", PROJECT_DIR / "16.深南电路_驱动因素分析_2026年.md"),
    ("foxconn", "工业富联", "601138.SH", "AI 服务器 / 交换机代工", "56.94", 11299.23, 7965, "12.7%", "三更：鸿海集团AI服务器以及交换机代工主体，Rubin时代份额会持续提升，广达、纬创27年才会进入小批量二供。未来业务稳步高增长，但代工业务PE低，未来靠利润不断往上顶市值，明确度高，可长期持有，最新建议买入价格60左右皆可。四更：Q3收入与利润均大涨，Q4 Rubin开始出货并持续提升份额，未来业务维持高增长，这波下跌跌出了很好的价格加上Q4业绩继续高增长，逢低布局。五更：Q4收入与利润继续大增，Q4 Rubin开始出货并持续提升份额，广达、纬创27年才会进入小批量二供。几乎是大A科技业绩高增长最明确、却最低PE的票，未来靠利润不断往上顶市值。台湾鸿海10月11月维持高增长，AI服务器板块11月再创新高，A股这波下跌跌出好价格，35以下都可找低点布局。", PROJECT_DIR / "17.工业富联_驱动因素分析_2026年.md"),
]

# 2026-12-25 (2027Q1) rating report, column M: "2027Q1 中间市值/亿".
REASONABLE_MARKET_CAPS = {
    "frd": 165.2,
    "yofc": 1906.5,
    "shkj": 1127,
    "dsjm": 1387.5,
    "rockchip": 900,
    "hudian": 1487.5,
    "innolight": 4712.5,
    "gigadevice": 1350,
    "weice": 153.45,
    "lianxun": 1120,
    "unisplendour": 682.5,
    "eoptolink": 304.2,
    "sanhuan": 1232,
    "shengyi": 1500,
    "siruipu": 303.6,
    "shennan": 1260,
    "foxconn": 7965,
}

# 2026-12-25 (2027Q1) rating report, column P: "本期推荐指数".
RECOMMENDATION_SCORES = {
    "frd": 6.8,
    "yofc": 7.5,
    "shkj": 7.4,
    "dsjm": 7.2,
    "rockchip": 7.2,
    "hudian": 7.7,
    "innolight": 7.1,
    "gigadevice": 6.4,
    "weice": 7.1,
    "lianxun": 7.7,
    "unisplendour": 7.2,
    "eoptolink": 7.0,
    "sanhuan": 7.5,
    "shengyi": 7.6,
    "siruipu": 7.6,
    "shennan": 7.5,
    "foxconn": 7.9,
}

# 2026-11-01 rating report, column O in 2027Q1 sheet: "上期推荐指数".
PREV_RECOMMENDATION_SCORES = {
    "frd": 6.8,
    "yofc": 7.8,
    "shkj": 7.4,
    "dsjm": 7.5,
    "rockchip": 7.3,
    "hudian": 7.8,
    "innolight": 7.4,
    "gigadevice": 6.8,
    "weice": 7.0,
    "lianxun": 7.8,
    "unisplendour": 7.4,
    "eoptolink": 7.0,
    "sanhuan": 7.6,
    "shengyi": 7.8,
    "siruipu": 7.7,
    "shennan": 7.6,
    "foxconn": 7.8,
}

# Dashboard selection: core 11 deep-research A-share pool (updated with 2027Q1 ratings).
DASHBOARD_COMPANY_IDS = [
    "rockchip", "hudian", "shengyi", "siruipu", "yofc",
    "dsjm", "sanhuan", "shennan", "foxconn", "unisplendour", "weice",
]

# All dashboard companies now have a research markdown source and a detail page.
DASHBOARD_ONLY_COMPANIES: list[dict] = []


def as_dict(row: tuple) -> dict:
    keys = ["id", "name", "code", "track", "start_price", "start_market_cap", "year_end_market_cap", "space", "source_note", "file"]
    data = dict(zip(keys, row))
    data["year_end_market_cap"] = REASONABLE_MARKET_CAPS[data["id"]]
    data["recommendation_score"] = RECOMMENDATION_SCORES[data["id"]]
    data["prev_recommendation_score"] = PREV_RECOMMENDATION_SCORES[data["id"]]
    data["file"] = Path(data["file"])
    data["current_market_cap"] = data["start_market_cap"]
    data["change_from_start"] = "0.0%"
    return data


def dashboard_only_as_dict(data: dict) -> dict:
    item = dict(data)
    item["current_market_cap"] = item["start_market_cap"]
    item["change_from_start"] = "0.0%"
    return item


def inline_markdown(text: str) -> str:
    placeholders: list[str] = []

    def stash_code(match: re.Match[str]) -> str:
        placeholders.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\u0000{len(placeholders) - 1}\u0000"

    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", stash_code, escaped)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*(.+?)\*", r"<em>\1</em>", escaped)
    for idx, value in enumerate(placeholders):
        escaped = escaped.replace(f"\u0000{idx}\u0000", value)
    return escaped


def display_width(text: str) -> int:
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*(.+?)\*", r"\1", text)
    width = 0
    for char in text:
        width += 2 if ord(char) > 127 else 1
    return width


def clamp(value: int, minimum: int, maximum: int) -> int:
    return max(minimum, min(maximum, value))


def column_bounds(header: str, index: int, col_count: int, headers: list[str]) -> tuple[int, int]:
    if header in {"序号", "#"}:
        return 52, 64
    if header in {"确定性", "状态", "判定", "归属", "归属判定", "类别", "类型", "频率"}:
        return 92, 150
    if "时间" in header or "日期" in header:
        return 130, 210
    if "来源" in header or "数据源" in header:
        return 150, 260
    if header in {"维度", "指标", "项目", "环节", "板块", "客户"}:
        return 140, 240
    if "事项" in header or "场景" in header or "对象" in header:
        return 220, 380
    if any(keyword in header for keyword in ["依据", "证据", "说明", "风险", "不确定", "关联", "关系", "判断", "结论", "备注", "定义", "表现"]):
        return 300, 560
    if col_count >= 5 and index > 0 and headers[0] in {"维度", "类别", "项目"}:
        return 220, 420
    return 170, 340


def column_widths(header: list[str], body: list[list[str]]) -> list[int]:
    widths: list[int] = []
    for index, name in enumerate(header):
        cells = [name] + [row[index] for row in body if index < len(row)]
        min_width, max_width = column_bounds(name, index, len(header), header)
        content_width = max(display_width(cell) for cell in cells) * 7 + 34
        widths.append(clamp(content_width, min_width, max_width))
    return widths


def table_to_html(lines: list[str]) -> str:
    rows = [[cell.strip() for cell in raw.strip().strip("|").split("|")] for raw in lines]
    if not rows:
        return ""
    header = rows[0]
    body = rows[2:] if len(rows) > 1 and re.match(r"^[\s|:\-]+$", lines[1]) else rows[1:]
    col_count = len(header)
    classes = [f"cols-{col_count}"]
    if header and header[0] in {"序号", "#"}:
        classes.append("index-table")
    out = [f"<div class=\"table-wrap\"><table class=\"{' '.join(classes)}\">"]
    widths = column_widths(header, body)
    out.append("<colgroup>" + "".join(f"<col style=\"width:{width}px\">" for width in widths) + "</colgroup>")
    out.append("<thead><tr>" + "".join(f"<th>{inline_markdown(cell)}</th>" for cell in header) + "</tr></thead>")
    out.append("<tbody>")
    for row in body:
        out.append("<tr>" + "".join(f"<td>{inline_markdown(cell)}</td>" for cell in row) + "</tr>")
    out.append("</tbody></table></div>")
    return "\n".join(out)


def markdown_to_html(markdown: str) -> str:
    lines = markdown.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    paragraph: list[str] = []
    table_lines: list[str] = []
    code_lines: list[str] = []
    in_code = False
    in_ul = False
    in_ol = False

    def flush_paragraph() -> None:
        nonlocal paragraph
        if paragraph:
            out.append("<p>" + inline_markdown(" ".join(line.strip() for line in paragraph)) + "</p>")
            paragraph = []

    def flush_table() -> None:
        nonlocal table_lines
        if table_lines:
            out.append(table_to_html(table_lines))
            table_lines = []

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    for raw in lines:
        line = raw.rstrip()
        stripped = line.strip()

        if stripped.startswith("```"):
            flush_paragraph()
            flush_table()
            close_lists()
            if in_code:
                out.append("<pre><code>" + html.escape("\n".join(code_lines)) + "</code></pre>")
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_lines.append(line)
            continue

        if stripped.startswith("|") and "|" in stripped[1:]:
            flush_paragraph()
            close_lists()
            table_lines.append(stripped)
            continue
        flush_table()

        if not stripped:
            flush_paragraph()
            close_lists()
            continue

        if re.fullmatch(r"-{3,}", stripped):
            flush_paragraph()
            close_lists()
            out.append("<hr>")
            continue

        heading = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if heading:
            flush_paragraph()
            close_lists()
            level = min(len(heading.group(1)) + 1, 6)
            out.append(f"<h{level}>{inline_markdown(heading.group(2))}</h{level}>")
            continue

        if stripped.startswith(">"):
            flush_paragraph()
            close_lists()
            out.append(f"<blockquote>{inline_markdown(stripped.lstrip('>').strip())}</blockquote>")
            continue

        unordered = re.match(r"^[-*]\s+(.+)$", stripped)
        if unordered:
            flush_paragraph()
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{inline_markdown(unordered.group(1))}</li>")
            continue

        ordered = re.match(r"^\d+[.)]\s+(.+)$", stripped)
        if ordered:
            flush_paragraph()
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{inline_markdown(ordered.group(1))}</li>")
            continue

        paragraph.append(line)

    flush_paragraph()
    flush_table()
    close_lists()
    if in_code:
        out.append("<pre><code>" + html.escape("\n".join(code_lines)) + "</code></pre>")
    return "\n".join(out)


def first_summary(markdown: str) -> str:
    for block in re.split(r"\n\s*\n", markdown):
        cleaned = block.strip()
        if not cleaned or cleaned.startswith("#") or cleaned.startswith("|") or cleaned.startswith("---"):
            continue
        cleaned = re.sub(r"[*_`>#]", "", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned[:130] + ("..." if len(cleaned) > 130 else "")
    return "已接入本地研读资料。"


def cap(value: float) -> str:
    return f"{float(value):,.0f} 亿"


def css() -> str:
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
body {
  margin: 0;
  font-family: "Inter", "Segoe UI", "Microsoft YaHei", Arial, sans-serif;
  background: var(--bg);
  color: var(--ink);
  letter-spacing: 0;
}
a { color: inherit; text-decoration: none; }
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
section, .research-article { margin-top: 24px; padding: 24px 26px; }
.section-head, .article-head { display: flex; justify-content: space-between; gap: 18px; align-items: end; margin-bottom: 16px; }
.source-image { display: grid; gap: 12px; }
.source-image img { width: 100%; height: auto; border: 1px solid var(--line-strong); border-radius: 6px; background: #fff; }
.company-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
.company-card { min-height: 128px; display: grid; align-content: start; gap: 8px; padding: 14px; border: 1px solid var(--line); border-radius: 6px; background: #fbfcfb; }
.company-card:hover { border-color: var(--teal); box-shadow: 0 8px 20px rgba(16,36,38,.08); }
.company-card strong { font-size: 18px; color: var(--teal-dark); }
.company-card span, .company-card em { color: var(--muted); font-style: normal; font-size: 13px; line-height: 1.5; }
.card-kicker { color: var(--blue) !important; font-weight: 700; }
.table-wrap { width: fit-content; max-width: 100%; overflow-x: auto; border: 1px solid var(--line); border-radius: 6px; }
table { width: auto; min-width: 0; max-width: none; border-collapse: collapse; background: #fff; table-layout: fixed; }
th, td { padding: 11px 12px; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; font-size: 13px; line-height: 1.55; }
th { color: #173237; background: #e7efed; font-weight: 800; white-space: normal; }
th, td { box-sizing: border-box; overflow-wrap: break-word; word-break: normal; }
th.baseline, td.baseline { background: var(--baseline); }
td a { display: block; color: var(--teal-dark); font-weight: 800; margin-bottom: 3px; }
td span { color: var(--muted); font-size: 12px; }
.weekly { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.monitor-box { padding: 16px; border: 1px solid var(--line); border-radius: 6px; background: #fbfcfb; }
.monitor-box h3 { margin: 0 0 10px; font-size: 16px; }
.monitor-box ul { margin: 0; padding-left: 18px; color: var(--muted); line-height: 1.75; }
.article-head { align-items: start; padding-bottom: 14px; border-bottom: 1px solid var(--line); }
.article-summary { margin: 16px 0; padding: 14px; border-left: 4px solid var(--gold); background: #fff8ee; color: #4c3b25; line-height: 1.75; }
.markdown-body { color: #1b2629; line-height: 1.82; font-size: 15px; }
.markdown-body h2, .markdown-body h3, .markdown-body h4 { margin: 28px 0 12px; color: #14282c; line-height: 1.35; }
.markdown-body h2 { font-size: 22px; } .markdown-body h3 { font-size: 18px; } .markdown-body h4 { font-size: 16px; }
.markdown-body p { margin: 12px 0; }
.markdown-body blockquote { margin: 14px 0; padding: 12px 14px; border-left: 4px solid var(--teal); background: var(--shade); color: #2f4247; }
.markdown-body pre { overflow-x: auto; padding: 14px; border-radius: 6px; background: #102426; color: #e9f4f1; line-height: 1.65; font-size: 13px; }
.markdown-body code { font-family: "Consolas", "SFMono-Regular", monospace; font-size: .92em; }
.markdown-body :not(pre) > code { padding: 2px 5px; border-radius: 4px; background: #edf1ef; color: #284144; }
.markdown-body ul, .markdown-body ol { padding-left: 22px; }
.mobile-bar { display: none; position: sticky; top: 0; z-index: 5; padding: 10px 12px 12px; background: #102426; color: #fff; border-bottom: 1px solid #0b1b1d; box-shadow: 0 8px 22px rgba(16,36,38,.16); }
.mobile-top { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.mobile-top strong { min-width: 0; font-size: 18px; line-height: 1.35; }
.mobile-menu-button { flex: 0 0 auto; min-height: 38px; padding: 0 13px; border-radius: 6px; border: 1px solid rgba(255,255,255,.25); background: #173438; color: #fff; font-size: 14px; font-weight: 700; }
.mobile-details { position: relative; }
.mobile-details summary { list-style: none; cursor: pointer; }
.mobile-details summary::-webkit-details-marker { display: none; }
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
  table { min-width: 680px; }
}
"""


def prepare() -> list[dict]:
    companies = [as_dict(row) for row in COMPANIES]
    for company in companies:
        markdown = company["file"].read_text(encoding="utf-8")
        company["summary"] = first_summary(markdown)
        company["content"] = markdown_to_html(markdown)
    return companies


def prepare_dashboard_companies(research_companies: list[dict] | None = None) -> list[dict]:
    research = research_companies or [as_dict(row) for row in COMPANIES]
    by_id = {company["id"]: dict(company) for company in research}
    by_id.update({company["id"]: dashboard_only_as_dict(company) for company in DASHBOARD_ONLY_COMPANIES if company["id"] not in by_id})
    selected = [by_id[company_id] for company_id in DASHBOARD_COMPANY_IDS]
    return sorted(selected, key=lambda company: company["recommendation_score"], reverse=True)


def nav(companies: list[dict], active: str, prefix: str = "") -> str:
    main = [
        ("index", "README 首页", f"{prefix}index.html"),
        ("dashboard", "公司池仪表盘", f"{prefix}dashboard.html"),
        ("weekly", "周度观察", f"{prefix}weekly.html"),
    ]
    main_links = "\n".join(f'<a class="nav-main {"active" if key == active else ""}" href="{url}">{label}</a>' for key, label, url in main)
    company_links = "\n".join(
        f'<a href="{prefix}companies/{c["id"]}.html" class="nav-company {"active" if c["id"] == active else ""}"><span>{c["name"]}</span><small>{c["track"]}</small></a>'
        for c in companies
    )
    return f"""
    <aside class="sidebar">
      <div class="brand">
        <strong>{SITE_TITLE}</strong>
        <span>Bloomberg Dashboard + Notion Markdown 架构 · 本地静态原型</span>
      </div>
      {main_links}
      <div class="nav-section-title">公司资料</div>
      {company_links}
    </aside>
    """


def mobile(companies: list[dict], prefix: str = "") -> str:
    company_links = "\n".join(
        f'<a class="mobile-menu-link" href="{prefix}companies/{c["id"]}.html">{c["name"]}<small>{c["track"]}</small></a>'
        for c in companies
    )
    return f"""
    <div class="mobile-bar">
      <div class="mobile-top">
        <strong>{SITE_TITLE}</strong>
        <details class="mobile-details">
          <summary class="mobile-menu-button">目录</summary>
          <div class="mobile-menu">
            <p class="mobile-menu-title">页面入口</p>
            <div class="mobile-menu-grid">
              <a class="mobile-menu-link" href="{prefix}index.html">README 首页</a>
              <a class="mobile-menu-link" href="{prefix}dashboard.html">公司池仪表盘</a>
              <a class="mobile-menu-link" href="{prefix}weekly.html">周度观察</a>
            </div>
            <div class="mobile-menu-section">公司资料</div>
            <div class="mobile-company-grid">{company_links}</div>
          </div>
        </details>
      </div>
      <nav class="mobile-quick" aria-label="常用入口">
        <a class="mobile-chip" href="{prefix}index.html">首页</a>
        <a class="mobile-chip" href="{prefix}dashboard.html">仪表盘</a>
        <a class="mobile-chip" href="{prefix}weekly.html">观察</a>
      </nav>
    </div>
    """


def shell_page(title: str, body: str, companies: list[dict], active: str, prefix: str = "") -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)} · {SITE_TITLE}</title>
  <link rel="stylesheet" href="{prefix}assets/site.css">
</head>
<body>
  {mobile(companies, prefix)}
  <div class="app">
    {nav(companies, active, prefix)}
    <main class="content">{body}</main>
  </div>
</body>
</html>
"""


def index_page(companies: list[dict]) -> str:
    cards = "\n".join(
        f"""
        <a class="company-card" href="companies/{c['id']}.html">
          <span class="card-kicker">{c['code']}</span>
          <strong>{c['name']}</strong>
          <span>{c['track']}</span>
          <em>起点市值 {cap(c['start_market_cap'])}</em>
        </a>
        """
        for c in companies
    )
    body = f"""
      <header class="hero">
        <div>
          <p class="eyebrow">README · 研究说明</p>
          <h1>{SITE_TITLE}</h1>
          <p>本页面以吴梓豪「半导体大佬的会议室」2026H2 A+H 股投资建议图片为原始观察池，并接入 8 篇已经完成的个人研读资料。页面用途是长期理解公司、跟踪产业变化与记录市值相对起点的变化，不构成买卖建议。</p>
        </div>
        <div class="hero-metrics">
          <div class="metric"><span>已接入资料</span><strong>{len(companies)} 家公司</strong></div>
          <div class="metric"><span>更新节奏</span><strong>周度观察</strong></div>
          <div class="metric"><span>价格呈现</span><strong>市值表格</strong></div>
        </div>
      </header>
      <section>
        <div class="section-head">
          <div>
            <p class="eyebrow">Source Image</p>
            <h2>吴梓豪 2026H2 投资建议图片</h2>
            <p>原图作为首页研究来源展示区保留，表格中的「目前市值」「年底市值」「目前至年底空间」用于第一版仪表盘的起点数据。</p>
          </div>
        </div>
        <div class="source-image">
          <img src="assets/{IMAGE_NAME}" alt="吴梓豪2026H2 A+H股投资建议原图">
          <p class="note">来源标注：吴梓豪「半导体大佬的会议室」2026H2 A+H 股投资建议。页面仅作个人研究归档与跟踪。</p>
        </div>
      </section>
      <section>
        <div class="section-head">
          <div>
            <p class="eyebrow">Company Pool</p>
            <h2>{len(companies)} 家公司资料入口</h2>
            <p>点击公司卡片会打开独立公司页面。当前版本保留资料原结构，暂不改写公司页内容。</p>
          </div>
        </div>
        <div class="company-grid">{cards}</div>
      </section>
    """
    return shell_page("README 首页", body, companies, "index")


def dashboard_page(companies: list[dict]) -> str:
    rows = "\n".join(
        f"""
        <tr>
          <td><a href="companies/{c['id']}.html">{c['name']}</a><span>{c['code']}</span></td>
          <td>{c['track']}</td>
          <td class="baseline">{c['start_price']}</td>
          <td class="baseline">{cap(c['start_market_cap'])}</td>
          <td>{cap(c['current_market_cap'])}</td>
          <td>{c['change_from_start']}</td>
          <td>{cap(c['year_end_market_cap'])}</td>
          <td>{c['space']}</td>
          <td>{c['source_note']}</td>
        </tr>
        """
        for c in companies
    )
    body = f"""
      <section>
        <div class="section-head">
          <div>
            <p class="eyebrow">Dashboard</p>
            <h1>公司池市值跟踪仪表盘</h1>
            <p>第一版以 2026-07-17 为起点。灰色列为起点数据；当前市值暂等于起点市值，后续每周更新后记录「距起点变化」和「距 2026 年底合理市值空间」。</p>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>公司</th>
                <th>强相关方向</th>
                <th class="baseline">07/17 股价</th>
                <th class="baseline">07/17 市值</th>
                <th>当前市值</th>
                <th>距起点变化</th>
                <th>26 年底合理市值</th>
                <th>目前至年底空间</th>
                <th>图片说明摘录</th>
              </tr>
            </thead>
            <tbody>{rows}</tbody>
          </table>
        </div>
        <p class="note">「合理市值」取自 09.07 评分表的「26年底合理市值/亿」，不代表投资建议；页面不展示基本面评级、估值高低判断或价格走势图。</p>
      </section>
    """
    return shell_page("公司池仪表盘", body, companies, "dashboard")


def weekly_page(companies: list[dict]) -> str:
    body = """
      <section>
        <div class="section-head">
          <div>
            <p class="eyebrow">Weekly Monitor</p>
            <h1>周度市场观察记录</h1>
            <p>这里预留给后续每周更新。记录事实与来源，不写买卖判断。</p>
          </div>
        </div>
        <div class="weekly">
          <div class="monitor-box">
            <h3>市场观察</h3>
            <ul>
              <li>AI CAPEX 与国内算力建设变化</li>
              <li>800G / 1.6T / CPO 产业链订单与产能变化</li>
              <li>AI PCB、液冷散热、存储周期的周度新闻</li>
            </ul>
          </div>
          <div class="monitor-box">
            <h3>公司观察</h3>
            <ul>
              <li>公告、业绩预告、机构调研与订单线索</li>
              <li>每周市值相对 2026-07-17 起点变化</li>
              <li>与原始研究假设不一致的新增信息</li>
            </ul>
          </div>
        </div>
      </section>
    """
    return shell_page("周度观察", body, companies, "weekly")


def company_page(company: dict, companies: list[dict]) -> str:
    body = f"""
      <article class="research-article">
        <div class="article-head">
          <div>
            <p class="eyebrow">{company['code']} · {company['track']}</p>
            <h1>{company['name']}研读资料</h1>
          </div>
        </div>
        <p class="article-summary">{html.escape(company['summary'])}</p>
        <div class="markdown-body">{company['content']}</div>
      </article>
    """
    return shell_page(f"{company['name']}研读资料", body, companies, company["id"], "../")


def write_site(base: Path, companies: list[dict]) -> None:
    (base / "assets").mkdir(parents=True, exist_ok=True)
    (base / "companies").mkdir(parents=True, exist_ok=True)
    (base / "assets" / "site.css").write_text(css(), encoding="utf-8", newline="\n")
    shutil.copy2(IMAGE_SOURCE, base / "assets" / IMAGE_NAME)
    (base / "index.html").write_text(index_page(companies), encoding="utf-8", newline="\n")
    (base / "dashboard.html").write_text(dashboard_page(companies), encoding="utf-8", newline="\n")
    (base / "weekly.html").write_text(weekly_page(companies), encoding="utf-8", newline="\n")
    for company in companies:
        (base / "companies" / f"{company['id']}.html").write_text(company_page(company, companies), encoding="utf-8", newline="\n")
    shutil.copy2(base / "index.html", base / "ai-industry-research-prototype.html")


def main() -> None:
    companies = prepare_dashboard_companies(prepare())
    write_site(OUTPUTS, companies)
    write_site(DEST, companies)


if __name__ == "__main__":
    main()
