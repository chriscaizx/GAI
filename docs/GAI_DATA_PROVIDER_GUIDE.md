# GAI 1.0 数据字典与 Provider

| 类别 | 本地可用与用途 | 当前模型输入和评级限制 |
|---|---|---|
| Equity | VTI/MCHI/EWU/EZU/EWJ/EWC/EMXC，CSI 300 总收益与 S&P 500 净总收益比较。13 个基金列含保留的历史列，11 个风险代理为活跃。MCHI 非 A 股宽基 | BLS CPI/就业和美国利率属于宏观传导。iFinD 单一 A 股 PE 样本有效，还需指数范围、时点及授权核验。PB、股息率只有字段元数据，盈利、共识修正和广度未接通 |
| Government | IEF 与 BWX 价格代理。私有收益对 CNY/USD 转换。没有专门的 CNY 主权防御产品 | 美国 Treasury 2Y/5Y/10Y 名义曲线实测。可形成美国利率判断，不能作为全球主权债评级。CNY 曲线、真实久期、实际利率、TR 待接 |
| Gold | GLD 价格代理，利率和汇率情景 | 利率为传导证据。现货、实际利率、广义美元、持仓流、央行需求没有在新外发白名单中验证 |
| Commodities | DBC 为期货 ETF 代理，历史曲线和展期贡献未拆 | 已核验版权的第二方油价与能源/金属/农业分项尚未接入。不能把单个 WTI 或 DBC 当现货总指数 |
| Cash | 现金零息用于模型。CNY 同业月频参考、USD 政策率本地参考。区别可投资回报 | Treasury 3M 是票面收益参考，非基金实际收益。SOFR、DR007、Shibor、个人产品费用及收益暂缺。不能根据单一利率评分 |

## Provider 与权利

- iFinD：历史行情使用 history_data、close 和 CPS2。每只基金复权收益口径仍待发行方/供应商确认。现有增量合并保留小段重叠、校验日期、异常值与缺失，在相同版本中锁定有效快照。实测最新日观察 2026-12-16，两基准 59 个完整月度观察。仅本机计算和展示，缓存持久化默认关闭。不外发、公开或导出持仓回报、价格、PE 和衍生数值。
- iFinD 字段：字典返回 ths_pe_stock、ths_pb_latest_stock、ths_dividend_rate_stock_stock。PE 先查基础函数 TD/LT 参数，一只 A 股在 2026-12-16 返回有效值，未收录实际值。仅为单字段单样本，不能扩展为全部成分已覆盖。PB、股息率参数/取数和日期序列未验证，未请求 EDB。
- 第一方 [Treasury 名义曲线 CSV](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve)：3M、2Y、5Y、10Y，观察 2026-12-16，本次取得的当年首期 2026-01-02。四条作为名义利率和期限传导。3M 是 par yield，票据折价和持有回报不等同。
- 第一方 [BLS API](https://www.bls.gov/developers/api_signature_v2.htm)：CUSR0000SA0 季调 CPI 和 LNS14000000 失业率，观察 2026-11，接口比较历史从 2025-01 起。按 BLS [公版说明](https://www.bls.gov/opub/copyright-information.htm) 审核必要字段，归因保留。
- FRED、ICE 和 iFinD 都不进入新研究外发白名单。旧证据仅用于历史兼容。ECB FX、BIS 和 World Bank 本地路径复用，其结果不自动进入 Kimi。US Treasury 采用其自有发布，来源及范围见 [Treasury 资料](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics)。公开研究报告路径暂禁，不能从本地权限推定公开展示许可。

权限注册表在 gai/desk/official_evidence.py。逐序列记录原始所有者、原系列、来源和政策 URL、许可版本、币种单位/频率、缓存、计算、模型和展示决策。输出增加观察日期、获取日期和当次历史起点。发布时点缺失标 null，禁止拿当前查询时间冒充发布日。持久化缓存保持关闭。

旧日更流程复用启动暖机、定时/手动刷新、增量合并和 60 秒冷却。公开资料在进程内最多一小时缓存，失败或过旧时标 Unavailable，私有行情失败保留上次数据并显示状态。历史点时版本需要专项数据许可和归因，未做额外商业接入。

中国优先补 NBS CPI/PMI、PBoC 政策、授权 CFETS 和中债。全球优先评估 IMF/World Bank 合法商品分组、第一方实际利率和 EIA 库存。没有授权、稳定发布、口径验证及首样本结果的系列保持未接入。
