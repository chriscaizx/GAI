# GAI 全球数据基础设施审计

## 结论与范围

**中美双投资者入口可以进入实施。** 既有资料足以支持一个本机、两种基准货币、全球代理资产配置与风险分析的 GAI 1.0。若验收要求是七类资产具有可由模型审阅的正式评级，当前数据与授权均不充分。技术取数成功、研究证据可用、可发外部模型、可公开展示是四项单独的判定。

主线为正在本机 8802 使用的 GAI 2.1，源自提交 `00cdb63` 并已换为方舟 Kimi。主仓库 2.1.1 至 2.1.3 的评级保护仅作为对照。没有改业务代码、Prompt、Committee 或部署，也没有调用 iFinD、EDB 或批量取数。本报告以既有成功记录、接口实现、已安装 iFinD Skill 1.1.0 和公开机构文档为证据。日期是已有记录的观察时点，不能解读为本轮新行情。

**以用途衡量 iFinD 覆盖。** 13 个风险资产代理覆盖六类的价格输入，两条本土权益比较覆盖中美。现金列由模型假设产生。按本报告的 45 项指标分组，iFinD 已证实的交集为 6 项价格或收益代理组，其中权益含中美指数证据，其他仍主要是 ETF 代理。若严格要求真现货、指数全收益、完整曲线及基本面，不能视为 6 项全部满足。iFinD 是组合历史价格的核心来源，当前没有已确认许可可以直接成为 Kimi 的私有数据来源。

## 1. 国家范围与兼容

| 接触点 | 当前行为 | 建议 |
|---|---|---|
| 新输入和 API | `gai/api.py` 的 `COUNTRY` 接受 US/CN/GB，`gai/desk/routes.py` 继承输入契约。另有预览、旧运行接口、公共 Worker 路由 | 为新建、预览和新行情定义独立的 US/CN 入口允许表。前端与后端同表验证。先检查市场页及公共入口再删控件 |
| Country Selector | `web/src/Profile.tsx` 有 US/CN/GB，`Builder.tsx` 有旧入口，`main.tsx` 传送委托画像 | 仅保留 China / CNY、United States / USD。地区偏好中的 GB 保留。禁止把它和 Country 下拉框共用一个枚举 |
| 基准币种及新画像 | `gai/registry.py` 的 `BASES`、`gai/data.py` 的 `COUNTRIES` 同时服务快照与历史 | 引入 active investor bases 和 historical bases 的区分。保留 GBP 快照读取、汇报和货币格式。不要把历史 GBP 重新换成 CNY/USD |
| 基准及行情 | `gai/daily.py` 刷新现含 `idxUS/idxCN/idxGB`、USD/GBP/CNY、BIS US+GB 和三国 CPI。GBP 位于硬依赖前四项 | 新快照只刷新 US/CN 本土基准和相应现金代理，按实际标价币种动态决定 FX 依赖。不要通过删除一个位置改变硬依赖集合的语义 |
| 资产宇宙与约束 | `gai/registry.py`、`universe.py`、`optimizer.py` 的 GB 同时可表示英国股票。基准配置包含英国袖套，`desk/finance.py` 还有 base-country 现金下限 | 保留英国资产的代码、币种、组合上限和地理识别。仅收敛面向新委托的本币政策。保留真实 GBP 报价时所需 FX 路径 |
| 汇率与风险 | `providers.py`、`fx.py`、`daily.py` 使用以 EUR 为分母的 FX 交叉换算。部分 ETF 在美国以 USD 交易，跨国经济敞口仍存在 | 同一日期的 USD→CNY 用 CNY/EUR 除以 USD/EUR。无未来日期且设置最大延迟。币种换算与经济敞口、对冲状态分别展示 |
| 报告和已存研究 | `gai/desk/store.py`、`controller.py`、`web/src/Desk.tsx` 从保存对象读取画像及快照版本 | GB 的已验证记录继续只读，包含原报告、GBP 金额和 FTSE 基准。旧待运行可明确停止继续并要求新建支持的委托。不得重写 hash、批量迁移或删除数据 |
| 公共运行线路 | `scripts/public_build.py`、`public_worker.mjs`、`public_host.py` 可能独立持有候选国家、默认数据和路由 | 实施时逐个检查。首页全球货币和 GBP 市场指标可以继续展示，旧公共静态产物与新委托入口分别验收 |

目标地域仍含美国、中国广义、英国、欧元区、日本、加拿大及新兴市场除中国，固定收益保留美国及美国外主权代理和 USD IG。英国不是要撤出的投资市场。EWC 是加拿大而非其他发达市场全集，EZU 是欧元区而非全欧洲，MCHI 不是境内 A 股宽基。EMXC 排除中国。全球债券、REITs、黄金和商品的覆盖以代理的实际范围为限。

## 2. iFinD 能力和已有实证

| 等级 | API / 字段 | 已知能力、范围与限制 |
|---|---|---|
| A · VERIFIED | `POST /api/v1/history_data`，`indicators=close`，ETF `functionpara.CPS="2"` | 13 只基金代理及 US/CN/GB 参考指数曾通过本地校验。近五年日线输入，聚合出 59 个共同月收益，2021-12-31 至 2026-11-30 是已有对齐区间。8802 启动记录的最新已验证日观察为 2026-12-15，US/CN/GB 三个 base 均有 59 个有效月期。CPS2 在 Skill 中为前复权分红再投，**每只跨市场代理的复权和派息处理仍需独立确认**。没有十年共同历史证据 |
| A · VERIFIED（连接探针） | `/api/v1/real_time_quotation`，`indicators=latest` | 已验证中国 A 股单个代码。只证明当时请求成功，不证明全市场、当前权限、延迟、Level 或已接入首页。首页的私有数据仍以历史面板最新已完成日为准 |
| B · CODE_ONLY | `history_data` 月频参数、`latest` 泛化到全部资产 | 月频请求有返回日行的历史记录，以本地日频聚合做确定处理。跨市场最新报价矩阵无成功记录 |
| C · DOCUMENTED_ONLY | `basic_data_service`（THS_BD），`date_sequence`（THS_DS） | Skill 明确支持指标和参数检索。PE/PB、盈利、久期、信用、资金流等具体字段 ID、证券类型、账户可用性、日期语义均未验证 |
| D · UNAVAILABLE（历史记录限定） | `edb_service`（THS_EDBQuery） | 代码可形成请求，但旧政策显示 EDB 不可用，已有示例收到 -4318。项目当时的 Skill 核查记为月额度超限。当前账户是否恢复或能用特定指标仍未知。本轮零 EDB 请求 |
| B / C · CODE_ONLY / DOCUMENTED_ONLY | 直接 iFinD FX、国债曲线或油等 | 当前换算走 ECB。账户范围之外的接口或资产，以字段为单位另行验证。GB FTSE 历史保留 |

ETF 核验范围为 VTI、MCHI、EWU、EZU、EWJ、EWC、EMXC、IEF、BWX、LQD、GLD、DBC、REET。CNY 权益参考是 CSI 300 总收益 `H00300.CSI`，USD 参考是 S&P 500 净总收益 `SPTR500N.GI`，历史 GBP 使用 FTSE 100 价格 `UKX.FS`。不同基准口径不可直接用于超额收益归因。先以供应商 Skill 解证资产代码和参数，再按许可验证和上线。证据见 [历史接口核查](data/ifind_coverage_report.md) 与 [许可边界](data/data_license_and_limitations.md)。

Provider 做鉴权、最小请求间隔、预算与缓存。应用启动暖机，历史增量使用有限重叠窗口并合并修订，支持人工和定时更新。每日应用刷新限 6 次并设 60 秒间隔。旧账户政策约五年、每月一百万历史单元约束，仅为当时证据。已有估算为 16 条价格序列初次约两万单元、同周重叠刷新约百余单元。没有当前额度、价格或账单。去掉 GB 本土指数后重新按实际证券×观察×字段算，保留 EWU。默认私有快照仅内存，运行期请求走后端。

## 3. 七类资产证据需求及总表

状态解释。**VERIFIED** 指已有本地成功记录，按后面的口径限定。**CODE_ONLY** 指代码可请求或实现，未实际验证本行范围。**DOCUMENTED_ONLY** 指候选官方文档或项目预留。**UNAVAILABLE** 指当前路径未提供或有历史阻断证据。**NOT_TESTED** 指没有对目标字段或口径完成检验。复合指标在同一格列出不同状态。相同项目的研究用途、有效历史、代理适用性均在下两列。最低历史是建议的基本质量门槛，不代表已取到数据。

证据角色 **D** 为直接观察，仅限相同地区、资产及指标口径。**M** 为宏观传导，**P** 为代理、计算或模型估计。权限键 **L** 为已核验技术接入的私有 iFinD，默认仅本机。**R** 为公开参考资料，逐序列审权后才能扩展用途。**F** 为当前经 FRED，AI 用途有条款疑义，详见权限。**X** 为商业、接入或权利未核验，禁止外发与公开展示。时间频率为实际或拟接入频率，明确区分。

| Asset | Indicator | Region | Current Provider | Verified Status | Frequency | History / 最低要求 | Permission | Gap / 研究用途与代理边界 |
|---|---|---|---|---|---|---|---|---|
| Equity | 指数价格 / 总收益 | CN/US + 全球各袖套 | iFinD ETF close、CSI 300 TR、S&P 500 NTR | VERIFIED 代理和两基准；全球指数 TR NOT_TESTED | 日→月 | 共同 59 月；配置估计至少 36 月 | L | D 价格趋势、P 敞口，确认派息/复权；MCHI 不等于 CSI 300 |
| Equity | PE | CN/US/全球 | 指数方、iFinD BD/DS 候选 | DOCUMENTED_ONLY | 日或月末 | 36 月及滚动/预期 EPS 口径 | X | D 估值；负盈利单列，不用利率代替 |
| Equity | PB | CN/US/全球 | 同上 | DOCUMENTED_ONLY | 月末/季报 | 36 月及有效账面权益 | X | D 相对估值；行业结构差异需分组 |
| Equity | 盈利增长 | CN/US/全球 | iFinD 候选、SEC/发行方 | DOCUMENTED_ONLY | 季 | ≥8 季及发布日期 | X/R | D 基本面，点时聚合；GDP 仅 M |
| Equity | 盈利修正 | CN/US/全球 | 共识数据商 | NOT_TESTED | 周/月 | ≥12 月有变更时间与样本 | X | D，必须保留 vintage；同比盈利不能替代修正 |
| Equity | 股息率 | CN/US/全球 | 基准方法和发行方 | DOCUMENTED_ONLY | 月 | ≥12 月股息与同日价格 | X/R | D，过去与预期分开，基金分配率仅产品级 |
| Equity | 权益风险溢价 | CN/US/全球 | 无既定估计模型 | UNAVAILABLE | 月（拟） | 同币种长期利率、现金流及可复算参数 | X/R | P 模型量，单日期十年债收益率不是溢价 |
| Equity | 市场广度 | CN/US/全球 | 交易所/点时成分候选 | NOT_TESTED | 日/周 | ≥252 交易日及历史成分 | X | D 广度；基准总价不能还原涨跌家数 |
| Government | 中美国债曲线 | CN/US | US FRED/公共 Treasury；CN 中债候选 | US VERIFIED 部分期限；CN DOCUMENTED_ONLY | 日 | US 既有观察对；拟至少 252 日、多期限同步 | F/R/X | D 本国曲线；2/10Y 为切片，不代表全球 |
| Government | 名义收益率 | CN/US/全球 | FRED DGS2/DGS10、Treasury | US VERIFIED；CN/全球 NOT_TESTED | 日 | 同日期限及历史区间 | F/R | D 本国，全球聚合需各袖套权重及币种 |
| Government | 实际收益率 | US；CN/全球 | FRED DFII10、Treasury TIPS | US VERIFIED；CN/全球 NOT_TESTED | 日 | ≥252 日，固定期限 | F/R | D 美国 TIPS；对金、股票为 M；名义减已实现 CPI 只能标明估算 |
| Government | 期限利差 | US/CN | 同日美债 10Y−2Y 本地算；中债拟 | US VERIFIED 派生逻辑及输入；CN DOCUMENTED_ONLY | 日 | ≥252 日，日期、曲线方法一致 | F/X | D 曲线形态，非期限溢价 |
| Government | 久期 | CN/US/全球 | 发行方基金资料、iFinD 候选 | NOT_TESTED | 月或季 | 可追溯实际组合久期及时间，≥12 期用于回看 | X/R | D 产品利率敏感度，现有情景参数是 P |
| Government | 债券总收益 | US/美国外/CN | iFinD IEF/BWX | VERIFIED 价格代理；指数 TR NOT_TESTED | 日→月 | 59 月代理，明确票息/汇率 | L/X | P 组合表现；中国本币防御袖套缺口 |
| Government | Term Premium | US/CN | NY Fed ACM 候选 | DOCUMENTED_ONLY | 日/月 | ≥36 月同模型 vintage | R | P 模型估计；期限利差不可替代 |
| Credit | IG OAS | US/CN/全球 | ICE via FRED 候选；中债信用曲线候选 | DOCUMENTED_ONLY | 日 | ≥252 日，同评级/期限/基准及可用段 | X/F | D 信用定价；中债名义曲线减国债为利差代理，不是 OAS |
| Credit | HY OAS | US/CN/全球 | ICE via FRED 候选 | DOCUMENTED_ONLY | 日 | ≥252 日；数据商当前下载窗口另核 | X/F | D 高收益信用，不用于描述 LQD 的 IG 风险 |
| Credit | 违约率 | CN/US/全球 | 评级机构/交易所 | NOT_TESTED | 月/季 | ≥20 季，违约口径与母体 | X | D，OAS 同时含流动性及风险溢价 |
| Credit | 评级迁移 | CN/US/全球 | 评级机构 | NOT_TESTED | 季/年 | ≥5 年 cohort 含撤评 | X | D 下调及转移矩阵，不用违约率直接代替 |
| Credit | 公司债收益 | USD IG/全球 | iFinD LQD | VERIFIED 价格代理；CN/全球 TR NOT_TESTED | 日→月 | 59 月代理 | L | P，区分利率久期和信用风险 |
| Credit | 信用风险溢价 | US/CN/全球 | 无既定归因 | UNAVAILABLE | 月（拟） | ≥36 月利差、预期损失/流动性口径 | X/R | P，OAS 不能当作扣除损失后的溢价 |
| Gold | 黄金现货价 | 全球/USD，另核 CNY | 指定官方价格发布或授权基准 | NOT_TESTED | 日/月 | ≥252 日，纯度/报价/结算口径 | X/R | D 现货；GLD 价格只作代理 |
| Gold | 黄金总收益 | 全球代理 | iFinD GLD | VERIFIED 价格代理；TR NOT_TESTED | 日→月 | 59 月代理及费用/汇率字段 | L | P ETF 表现；无票息，费用和汇率另列 |
| Gold | 实际收益率 | US | FRED DFII10 | VERIFIED 历史调用 | 日 | 最新与前值，拟 ≥252 日 | F | M 机会成本，不是持有黄金的收益 |
| Gold | USD 指数 | US/全球传导 | FRED DTWEXBGS | VERIFIED 历史调用 | 日 | 最新与前值，拟 ≥252 日 | F | M 广义美元指数；别标成 ICE DXY |
| Gold | ETF 流量 | US/全球 | 发行方、WGC 候选 | DOCUMENTED_ONLY | 日/周/月 | ≥12 月份额和申赎口径 | X | D 资金流，AUM 变化混含价格，不能直接代替 |
| Gold | 央行需求 | 全球 | IMF/央行储备或 WGC 候选 | DOCUMENTED_ONLY | 月/季 | ≥8 季、单位和公布滞后 | R/X | D 需求线索；持仓变化与净买入分别建模 |
| Commodities | 广谱商品指数 | 全球 | iFinD DBC；IMF/WB 候选 | VERIFIED 代理；现货指数接口 DOCUMENTED_ONLY | 日→月 / 月 | 59 月 DBC；候选至少 36 月 | L/R | P 期货基金；IMF 现货指数不等于可投资期货收益 |
| Commodities | 能源、金属、农业 | US/全球 | FRED DCOILWTICO；IMF/WB 分组 | WTI VERIFIED；金属/农业 DOCUMENTED_ONLY | 日/月 | ≥36 月各子类及单位 | F/R | D WTI 对该原油，作为广谱商品仅 M |
| Commodities | 库存 | 美国能源/全球 | EIA 候选 | DOCUMENTED_ONLY | 周/月 | ≥3 年可季调同周对比 | R | D 分品种，原油库存不能覆盖粮食或金属 |
| Commodities | 供需 | US/全球 | EIA/USDA/IMF 公开材料候选 | DOCUMENTED_ONLY | 月/季 | ≥3 年、实际与预测分列 | R | D 分品种，PMI 仅 M |
| Commodities | 期货曲线 | 各品种 | 交易所/授权数据 | NOT_TESTED | 日 | ≥252 日逐合约报价、到期/日历 | X | D 曲线、展期条件，现货无此信息 |
| Commodities | Roll Yield | 各指数/ETF | 无可复算逐合约数据 | UNAVAILABLE | 日/月（拟） | ≥252 日、指数滚动规则和价差 | X | P 展期贡献，基金与现货之差混含其他因素 |
| REITs | REIT 指数 | 全球/US/CN | iFinD REET；FTSE/Nareit 候选 | VERIFIED 价格代理；指数 TR NOT_TESTED | 日→月 | 59 月代理 | L/X | P，不能代表中国公募 REIT 基准 |
| REITs | 分配收益率 | 全球/US/CN | 发行方报表/指数方 | DOCUMENTED_ONLY | 月/季 | ≥12 月现金分配与对应价格 | X/R | D，区分经常性、特别分配和基金费用 |
| REITs | 租金增长 | 全球/US/CN | 发行方/SEC/Nareit | DOCUMENTED_ONLY | 季 | ≥8 季同物业/同类型 | R/X | D，名义 CPI 仅 M |
| REITs | Cap Rate | 市场与物业层级 | 发行方/交易数据商 | NOT_TESTED | 季 | ≥8 季 NOI 和可比资产价格 | X | D 或 P 估计，不能用股息率代替 |
| REITs | 出租率 | 市场与物业层级 | 发行方/SEC/Nareit | DOCUMENTED_ONLY | 季 | ≥8 季同口径可租面积 | R/X | D，同物业数据优先 |
| REITs | 融资成本 | US/全球 | FRED DGS10/DFII10；发行方融资候选 | VERIFIED 利率 M；实际成本 NOT_TESTED | 日/季 | ≥8 季加权利率、债期限与浮息比例 | F/R/X | D 产品成本，主权利率仅 M |
| Cash | CNY 短端利率 | CN | OECD 三月同业 via FRED；CFETS 候选 | VERIFIED 现有月度参考；DR007/Shibor 未接入 | 月/拟日 | 旧 58/59、更新日志 59/59 有效期，目标逐日与月聚合 | F/R | D 同业参考；对投资者实际现金仅 P |
| Cash | USD 短端利率 | US | BIS policy/FEDFUNDS，NY Fed SOFR 候选 | VERIFIED 政策代理；SOFR DOCUMENTED_ONLY | 月/拟日 | 59 月本地参考，拟 ≥252 日 SOFR | R/F | D 短端资金基准，非账户收益 |
| Cash | Treasury Bill Yield | US/CN | FRED DGS3MO、Treasury；中债三月券候选 | US VERIFIED；CN DOCUMENTED_ONLY | 日 | ≥252 日、票据折价与投资收益口径 | F/R/X | D 短债报价；DGS3MO 为恒定期限名义基准，非基金回报 |
| Cash | 存款利率 | CN/US | 银行/FDIC 等候选 | NOT_TESTED | 周/月 | ≥12 月，金额、期限、地区及费用 | X/R | D 合格客户利率，政策率不得替代 |
| Cash | 货币市场收益 | CN/US | 未接入产品级序列 | UNAVAILABLE | 日/月（拟） | ≥12 月份额、费后分配或复权净值 | X | D 投资现金；模型零利息现金不是实测 |
| Cash | 实际现金回报 | CN/US | CPI + 现金收益未完成同窗拼合 | UNAVAILABLE | 月（拟） | ≥36 月，同本币、同期间及发布日期 | R/X | P 实际持有回报，使用 `(1+r)/(1+π)-1` 而非减年度 CPI 到月回报 |

## 4. 区域判断

- **中国 / CNY**。现有 CSI 300 总收益比较、MCHI 广义权益代理、ECB 换算和 OECD 三个月同业参考足以支撑初步画像和投资组合情景。缺可投资本币政府债或货币市场代理、可靠的每日资金面、CNY 曲线、NBS 宏观发布时间以及 A 股估值与盈利。不能用 MCHI 的收益直接代表在岸 CNY 权益，也不能以中间/参考汇率假定个人执行汇率。
- **美国 / USD**。有 S&P 500 净总收益、VTI/IEF/LQD 与利率、就业、通胀、政策和美元数据。美国政府和现金的**曲线/利率观察**覆盖最好。仍缺持仓级久期、信用 OAS 权利、指数盈利与万得/FactSet 类预期修正，以及真实资金到账收益。现有 UST 曲线支持利率判断，但全球政府债资产不能只据美国数据超配。
- **全球**。ETF 代理足够做同币种组合估计和压力模拟。实际市场、资产类别和投资者渠道映射尚不完整。交易币种不是经济币种，无授权持仓穿透时只展示代理范围。英国、欧洲、日本及新兴市场的价量、宏观、FX 保留。全球方向不可由 US 代理单独认定。

## 5. 公共补充来源与权限

下表的缓存、模型和展示是建议许可判定，不是新授权。**待核** = 不进入生产外发或公开显示，直到完成书面条款/权利人确认。历史跨度只列已核对的官方档案或现有应用区间。开放网站不等于开放机器接口。

| 来源 | 指标、交付、频率与历史 | 本地缓存 / Kimi / 网页 |
|---|---|---|
| [国家统计局](https://www.stats.gov.cn/)、[国家数据](https://data.stats.gov.cn/) | CPI/PPI/官方 PMI 月度、GDP 季度、发布页和可下载表。按项目记录首期、修订及当期可用档案。门户需 JS，本轮未验证稳定公开 API | 原始发布的本地提取条款核对后使用。批量缓存、外发与再发布逐项待核 |
| [中国人民银行](https://www.pbc.gov.cn/zhengcehuobisi/125207/125213/125431/index.html) | 公开市场逐公告、7 天逆回购政策工具，公告史分工具。政策率、操作量与市场成交利率单列 | 优先校验发布日和公告链接。三项用途待确认，不能假设市场序列有开放授权 |
| [中国货币网](https://www.chinamoney.com.cn/chinese/acserv/)、[Shibor](https://www.chinamoney.com.cn/chinese/bkshibor/) | Shibor、在岸回购/FX 基准，交易日发布，网站提供分期限历史入口。DR007 的数据产品、历史起点和文件路线须逐项确认 | Shibor 页面允许依网站规则合理使用。商业缓存、Kimi 和公开显示待核。中间价非成交价 |
| [财政部曲线编制](https://yield.chinabond.com.cn/cbweb-czb-web/czb/bzcxsmDown?locale=cn_ZH)、[中债曲线](https://yield.chinabond.com.cn/) | 中、短、长国债和信用期限组，交易日日终；标准期限/整年下载。实际从何年可取按档案核验 | 下载可得不等于商业再分发。三项用途及曲线归属待核 |
| [US Treasury](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rate-archives) | CSV/XML 日名义曲线档案 1990 起、实际曲线 2003 起、票据档案 2002 起，当前与档案接口分别处理 | 自有官方序列归属和站点条款确认后，建议缓存/展示并引用。Kimi 仅送通过审核的字段、时期和必要上下文 |
| [BLS API](https://www.bls.gov/bls/api_features.htm)、[BLS 版权](https://www.bls.gov/opub/copyright-information.htm) | CPI/CES/CPS 月频，JSON/表格，历史按系列。先验证季调/非季调、就业人群和发布日 | 自有公版统计可作为三个用途候选并注明来源。仍验 API 限额、第三方例外和外部模型的传输规则 |
| [BEA API](https://apps.bea.gov/API/docs/)、[BEA 复用政策](https://www.bea.gov/help/faq/145) | NIPA、GDP 季频、PCE 月频，API 注册；各表格起点与版本取元数据 | 通常公版且有例外。按表审核后适用缓存与展示，Kimi 使用最小数据片 |
| [Fed 数据发布](https://www.federalreserve.gov/data.htm)、[NY Fed SOFR](https://www.newyorkfed.org/markets/reference-rates/sofr)、[ACM](https://www.newyorkfed.org/research/data_indicators/term-premia-tabs) | 政策/H.15、SOFR 日频、期限溢价模型文件，按具体产品下载和版本。不能把 ACM 作为直接市场观察 | 确认原机构条款，尤其第三方和 NY Fed 条款。三项用途逐序列确认，直接来源优于转发 |
| [FRED 法律条款](https://fred.stlouisfed.org/legal/)、[ICE IG](https://fred.stlouisfed.org/series/BAMLC0A0CM)、[ICE HY](https://fred.stlouisfed.org/series/BAMLH0A0HYM2) | 已有代码走 CSV 图表接口，12 个/13 个不等的运行覆盖，存档合集 13 项均有返回。ICE 两个 OAS 为日频候选，当前下载历史限制另核 | 有逐序列版权和 AI 相关限制，传给 Kimi **不予放行**，直到用途确认。数字或本地派生都不自动豁免。缓存和网站也按系列及用途审批，ICE 需特别授权 |
| [ECB 汇率档案](https://www.ecb.europa.eu/stats/ecb_statistics/sdmx/html/index.en.html)、[ESCB 再利用](https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html) | 已接 EXR 及历史 XML，官方 EUR 日参考汇率档案自 1999，币种首期需分别确认 | 自有公开原值留元数据、署名且遵守不改写条件，第三方除外。CNY/USD 自算另标。Kimi 传输和加工展示上线前复核条款，非执行报价 |
| [BIS 政策利率](https://www.bis.org/pages/statistics/cbpol-doc.pdf)、[BIS 使用条款](https://data.bis.org/help/legal) | SDMX/CSV 日/月，现有代码取 US/GB 月。候选 CN 检查有效政策工具及制度变更，各国起点不同 | 数据门户条款允许统计再利用但要求来源及翻译说明、不可误导。区分 BIS 自有发布和第三方。按数据集审权后选择缓存、展示及最小传输 |
| [World Bank WDI CPI](https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG)、[Pink Sheet](https://www.worldbank.org/en/research/commodity-markets?language=en)、[许可](https://datacatalog.worldbank.org/public-licenses) | CPI 年频背景已接，应用取最新年度。Pink Sheet 日频交易不可替代，月度表和历史文件待接入，首期按列 | WB 自有开放数据通常 CC BY 4.0，第三方例外。保留来源与修改声明。审单项权利后判断缓存、Kimi、展示 |
| [IMF PCPS](https://data.imf.org/en/Datasets/PCPS)、[发布与下载](https://www.imf.org/en/Research/commodity-prices)、[IMF 权利](https://www.imf.org/en/About/copyright-and-terms) | 月度商品指数/分组/单品，IMF 下载，系列起点不假定一致。储备另核源、单位、滞后 | IMF 自有及适用开放统计依数据条款，第三方和用途限制逐项查。缓存、Kimi 和展示需合规判定及引用 |
| [EIA API 条款](https://www.eia.gov/opendata/terms-of-service.php)、[EIA 复用](https://www.eia.gov/about/copyrights_reuse.php) | 周度美国石油库存和月度供需候选，API 与发布页，分项确认历史 | EIA 自有公版可缓存/展示候选，署名且不误表；第三方排除。Kimi 只取已审许可、可归因的分项 |
| [SEC EDGAR](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)、[Nareit 数据](https://www.reit.com/reit-data/reit-market-data) | SEC JSON XBRL 按季/年与实时申报时间。Nareit 报表和指数公开页，年度市值从 1972，不能外推每一字段历史 | SEC 机器访问要求与发行人材料权利各审。指数、成分、预测和 REIT 汇总的缓存/外发/展示均需按权利人确认 |

### 权限风险

1. **首要风险是 FRED。** 当前 `desk/feeds.py` 自行写入 `permission="public research"`，`desk/research.py` 将数值及前值送给 Kimi。这个字段是程序标记，不能作为权利凭证。FRED 条款明确限制服务或内容与 AI 软件开发或训练相关的用途，且第三方系列另有限制。仅推理是否涵盖不能凭本审计直接定性，生产运行须先确认并记录书面许可，或使用允许用途的第一方源重建输入。审核完成前建议暂停这条外发路径。Kimi 今次审计只收到系统结构和指标名，未收到 FRED 观测、账户或行情。 [FRED 条款](https://fred.stlouisfed.org/legal/)
2. **iFinD 技术可用不构成许可。** 原始价格、分红复权及从其算出的收益、评级、持仓、风险、历史结果均按私有处理。缓存时限、衍生、课程演示、网页、外包处理、跨境/地域限制须分项确认。保留 `GAI_LICENSED_CACHE` 和 `GAI_SAVE_DERIVED` 默认关闭。
3. **两条模型边界。** 主线 2.1 的较旧许可说明写过真实研究不开外部模型；当前代码允许用公开背景做外部研究，私有优化和数字仍留本机。这是文档与实现差异，不能解读为对公开源的默认传输授权。外发最小画像也应有明确目的和隐私管理；绝对本金、账户记录、私有相关性、风险数字及可反推的数据禁出。
4. **公开页面和许可隔离。** 公共行情只允许经批准的公开系列与带归因的计算结果。数据份额、指数商受限材料以及授权失效/过期快照均需 fail closed。标注 provider、original_owner、release、observation、vintage、许可版本、缓存/传输/展示权限。

## 6. Agent 对照与评级边界

运行时有五个角色。下表的权益、固收、黄金商品、REITs 与现金是 Multi-Asset Researcher 内部研究能力，当前没有五个已独立调用的子模型。公开工具只有 Macro 与 Assets 的固定 FRED 列表。CIO 承接结果，委员会是同 CIO 的审核阶段。

| 角色 | 当前输入与需求 | 缺口及降级 |
|---|---|---|
| Chief Economist | 画像范围、宏观摘要、各类观点与情景。需要中美增长、通胀、金融条件、全球传导时间轴 | 中国数据主要为 FX 和本地年 CPI 背景，后者不在当前模型工具。地区缺口显式列出，不把 US 当全球 |
| Global Macro | FRED 就业、CPI/PCE、政策、利率、美元、油。应加 GDP、CN CPI/PMI/政策、外部情景及发布日 | 保留证据 ID 和前期方向。未见 GDP、PMI 或政策文件不能宣称。FRED 外发经审权前停用 |
| Equity Research | 需要点时价格/盈利/估值/股息与广度。现有外发主要是美国宏观 | 本地价格研究与宏观条件分列。未有同范围估值及盈利前不发正式区域评级 |
| Fixed Income / Credit | 需要曲线、久期、OAS、信贷、总收益。已有 US 曲线、模型情景和本地 IEF/BWX/LQD | 美国利率观点在授权后可作独立 US 袖套。全球主权需地域覆盖；信用只作利率和宏观传导，OAS 与久期补齐再评 |
| Gold & Commodities | 实际利率、美元、WTI 有观察。需要黄金现货、实物/ETF 流及商品分组/期限结构 | 可谈机会成本与油价方向。GLD/DBC 本地价格趋势独立。禁止把 WTI 当商品整体 |
| REITs | 需要物业经营、分配、融资、估值。现有是长端利率和本地 REET | 只形成利率敏感性和本地趋势。缺经营/产品证据时 Not Rated |
| Cash | 需要本币利率、可投资账户或货基费后收益及通胀。USD 票据、BIS 政策和 CNY 同业参考 | 本地机会成本可估，明确不是产品回报。零息假设独立。两国实际现金收益评级暂缺 |
| CIO Committee | 看证据链、研究范围和候选。Risk reviewer 独立看可披露决策，真正财务硬校验留本地 | 分开审核直接证据、宏观方向、代理、结论和执行许可。缺失可通过披露而不给分，虚构或错范围必须退回或阻断 |

**评级交付结论。** 审计口径下，七类全球级正式基本面评级目前没有一项能同时通过直接覆盖、时效、研究阈值和外发授权四关。US 国债曲线及 USD 现金机会成本是最接近的窄范围主题，授权和产品口径确认后才允许正式袖套判断。宏观暂定观点可涵盖股票、主权债、信用、黄金、商品、REITs、现金，但必须清楚限于折现率、政策、美元、单品与经济传导链，不得伪装成正式档位或战术指令。在当前已知证据下，若交付字段是七类正式评分，应标记 **Not Rated**，保留经授权的本地价格指标及独立宏观叙述。旧版 2.1 曾出数值，只说明旧规则允许代理判断，不是已补齐直接证据。详见 [实施优先级](GAI_DATA_PRIORITY_ROADMAP.md)。

## 7. Kimi 审计和 Codex 复核

方舟 Kimi 3.1 Pro（kimi-k3-1-pro-261024）实际完成一次审计，状态 completed，1773 tokens。回执 resp_021797432374299ffa6de5c2b897780065677c7b474feacc96bba，文本 SHA-256 1ced69dca6ba4c90c0fceb6f1b28334ee886b5e2da38f10a46361ca673bc197b。模型仅收到代码结构、公开指标名、需求及待核权利线索。Kimi 未执行账户数据核查。本轮未调用 DeepSeek 或豆包。

| Kimi 发现 | Codex 独立核查及调整 |
|---|---|
| 基准国家与全球敞口分离 | Profile 的两个数组及资产注册表证实意图已分离，日常刷新却仍把 GBP 列入硬依赖。实施应拆依赖，单删下拉框无效 |
| 价格覆盖和证据覆盖不等价 | 本地成功记录明确只验证 close、复权请求和日期覆盖。直接价格有价值，但不能推断 PE、盈利、久期或完全总收益 |
| 公共标签不能授权外发 | 复核 FRED 官方条款和 ICE OAS 的逐序列声明。AI 用途、不同权利人和模型外发单独审核 |
| 同样的缺失不应触发无限修复 | 2.1 已有有限修复，但整数评分契约会逼迫代理入分。后续版本已有 null 区分。应将缺口和夸大结论分别路由。Kimi 分组混合了股票地域与资产类，本报告改按七类、45 指标验收 |
| 建议多类适配器支撑完整研究 | 下一阶段无需先建 7 个重量级适配器。先做权利层、中美宏观/资金面和日频本地证据，再补能改变评价的字段 |
| 候选来源许可均未验证 | 上线许可尚未获得。公开条款有明显差别，本报告逐项区分 BLS/BEA 自有统计公版声明、ECB/BIS 复用条件、WB 数据集许可及 ICE 第三方权利。它们不自动批准整条模型运行链 |

复核材料见 [2.1 运行审查](evidence/gai21/review.md)、[脱敏调用覆盖](evidence/gai21/runs.json)、[历史 2.1.2 Kimi 验证](evidence/gai212/verified-6fe31ffe.json)、[数据字典](data/data_dictionary.md) 及第一方文档。
