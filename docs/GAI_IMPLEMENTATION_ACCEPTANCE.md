# GAI 1.0 技术验收

本机端口 8810。独立分支 gai/five-asset-v1。原 2.1 8802 服务和主分支保留。公开站点和 GitHub 均未更新。

## 验收结果

| 场景 | 验收结果 | 证据 |
|---|---|---|
| A 中国 | 已通过真实 Kimi 与实际本机 iFinD。合成画像 750,000 CNY，五类都可选。五角色工作流 10 次调用后 VERIFIED。CNY、五类结果、IG/REIT 零权重、金额合计和风险校验通过 | [中国最终回执](evidence/gai-v1/china-final.json)，[真实浏览器](evidence/gai-v1/browser-live.txt) |
| B 美国 | 已通过。合成画像 120,000 USD，用实际本机 iFinD。Kimi 9 次调用后 VERIFIED，五类配置、金额和风险通过。市场初始化无 GBP | [美国最终回执](evidence/gai-v1/us-final.json)，[真实浏览器](evidence/gai-v1/browser-live-us.txt) |
| C 缺少直接证据 | 中美两份真实案例的五类均为 NOT_RATED，最终报告仍 VERIFIED。回归测试覆盖 null、MACRO_ONLY 和可校验的 Neutral。没有战术强制调整 | [回归测试](evidence/gai-v1/tests.txt) |
| D 数据权限 | 官方 Treasury/BLS 批次六序列通过。伪造 public research 标记不能把 iFinD、ICE、FRED 或不匹配 URL 转为外发许可。公开 AI 入口暂关闭 | [公开源验证](evidence/gai-v1/official-source-status.txt) |
| E 修改与失败 | 有真实宏观/策略失败样本，未交付。无证据、预算不足、恢复、有限返工和校验失败用自动化样例覆盖。没有声称复验产生了实际三轮修复 | [中国首次](evidence/gai-v1/china-initial.json)，[测试](evidence/gai-v1/tests.txt) |
| F 本金和配置 | CN/US 两档本金及风险界限测试通过，配置金额按分核对、组合总权重 100%、退役袖套为零。没有真实券商执行规则，因此不保证交易数量与费用 | [测试](evidence/gai-v1/tests.txt) |

140 项 Python 测试通过，前端生产构建通过，有原有的大文件警告。真实浏览器已检查 390px、1440px 的中美入口、资产选择和合成报告，并以中美实际通过的研究验证结果展示。启动可在本分支目录中使用项目虚拟环境执行 run.py；已构建前端可由本机 FastAPI 服务。需要市场模式时配置后台自己的 iFinD 凭证和 GAI_KIMI_EP，再使用 run.py --market。此处未保存密钥或账户原始数据。

中国首轮在宏观 JSON 处遇阻，美国首轮在策略文本审查处遇阻。方舟 JSON 格式的探测通过后才启用；该适配器改变响应格式，金融校验与权限保留。Kimi 的开发回执记录完整返回状态、计量和正文哈希。完整 Provider 草案达到上限，Kimi 交付两个解析函数的小包，Codex 限定许可后编写集成。仅用 Kimi。

## 覆盖与限制

实测 11 个活跃风险代理和模型现金，两个基准货币均有 59 个完整月期。只有四个 Treasury 名义利率和两个 BLS 宏观序列经过新外发路径实测。iFinD 只验证了一只 A 股市盈率点位，仍为本机数据；未验证指数估值、CNY 曲线及货基回报、黄金现货及流量、广谱商品与期货曲线。没有大规模 EDB 请求。五类的正式评级能力不能用价格覆盖比例代替。详见 [Provider 字典](GAI_DATA_PROVIDER_GUIDE.md)。

正式评级完全缺失属于当前数据覆盖结论。两份可核验报告使用 Kimi 的真实研究与评审，再由本地财务计算交付战略配置。发布前优先补 CNY 直接利率和可投资防御袖套、中美宽基基本面以及黄金和商品可用数据。当前结论只放行本机原型使用，公开产品金融数据仍需审权。
