# GAI 2.2 · Research evidence and tactical allocation

The project uses the existing five-asset workflow and two investor bases, China/CNY and US/USD. Geography in the existing equity and sovereign universe still includes international exposure. The historical 1.0 methodology stays available in archived verified results.

## Verified on 2026-12-17

| Investor profile | Research run | Committee | Risk | Outcome |
|---|---|---|---|---|
| China / CNY | `76544117` | PASS_WITH_LIMITATIONS | PASS | IEF sleeve +1. No approved offset, so the tactical vector stayed zero. |
| US / USD | `ff6f7593` | PASS_WITH_LIMITATIONS | PASS | IEF sleeve +1, USD cash opportunity cost Neutral. A funded tactical adjustment survived all financial gates. |

Actual private histories used the 2026-12-16 iFinD snapshot. Both base currencies had 59 complete monthly observations. The same tool run used five daily Treasury observations dated December 16 and four monthly BLS observations for November, including newly added DFII10, core CPI and payrolls. The local NBS release index yielded November headline CPI. NBS evidence stayed outside Ark. No licensed numbers, full profiles, allocations or restricted data are in these receipts. See [China runtime](evidence/gai22/cn-runtime.json), [US runtime](evidence/gai22/us-runtime.json).

## Rating gap matrix

| Asset | Minimum scope-matched evidence | Agent-visible today | Decision and next blocking input |
|---|---|---|---|
| Equity | Proxy-level valuation and a scoped earnings or fundamental driver. Supporting dividend, breadth and balance of risk | BLS labor and inflation, Treasury rate context. The previously verified iFinD A-share PE sample is local and refers to a narrower universe than MCHI | Global and regional scores withheld. Add ETF/benchmark-matched valuation and earnings series with rights before enabling regional scores. Do not infer global valuations from CSI 300 or a single SEC issuer. |
| Government bonds | Matching sovereign curve and corroboration for a bounded regional view. Global coverage needs representative ex-US observations; high conviction needs fund duration and yield | US nominal curve, same-date corroboration, real yield | IEF sleeve rated in both runs. Global class withheld. Need ex-US and CNY sovereign evidence and a validated CNY duration proxy. Constant maturity rates are market references. |
| Gold | Identified spot series with a fresh real-yield, FX or physical-market corroboration. Flow and official-sector demand strengthen conviction | Treasury real yield. Licensed ETF prices stay local | Score withheld. Add permission-cleared spot series, then authenticated holdings or demand data. ETF price and AUM change are separate from spot and flow. |
| Commodities | Broad basket or matched investable proxy and representative data on supply, inventories or multiple submarkets | Macro context only. DBC history stays local | Score withheld. Verify Pink Sheet and/or equivalent diversified physical data. EIA oil can support an energy view. A spot index cannot stand in for futures returns and roll. |
| Cash | Local short-term benchmark and first-party local inflation corroboration | USD 3M Treasury and BLS headline/core CPI. China CPI is local only and domestic short rates were not approved | USD opportunity-cost rating supported. CNY cash remains unrated. Actual product return and unremunerated cash remain separate. |

## Source controls and implementation status

- The runnable registry is `gai/desk/official_evidence.py`. The [supplemental source registry](evidence/gai22/source-registry.json) records candidates and transfer restrictions. A provider series code in the payload refers to its original owner. Treasury and BLS transport paths use original producers and deduplicate requested series. Historical lookback caching is in memory. Existing private market refresh remains separate.
- The NBS provider fetches its release index on demand and caches the validated headline in memory. Official publication dates without independently parsed metadata are left unknown. GDP, PMI, PPI, industry, activity and monetary series still need validated parsers and rights. [NBS releases](https://www.stats.gov.cn/sj/zxfb/), [NBS use terms](https://www.stats.gov.cn/wzgl/202302/t20230217_1912857.html).
- ChinaBond's overview parser is local only. No automated ChinaBond history ingestion, CNY curve percentiles or transfer to an external model were enabled. ChinaBond requires written permission for product development using its valuation data. The iFinD BD and DS interface families were identified from the installed official skill, but no new regional fundamentals field is labeled verified. [ChinaBond curve and use terms](https://yield.chinabond.com.cn/cbweb-mn/yield_main?locale=CN), [iFinD API portal](https://quantapi.51ifind.com/).
- GDP/GDPC1 and core PCE are BEA quarterly/monthly candidates. CPIAUCSL/CPILFESL and UNRATE/PAYEMS are monthly BLS series. INDPRO and FEDFUNDS are monthly Federal Reserve references. SOFR is a New York Fed daily reference rate. DGS3MO, DGS2, DGS10 and DFII10 are daily Treasury rate mappings. T10Y2Y can be computed locally from same-date yield levels. DTWEXBGS is the Board's H.10 daily index and NFCI is the Chicago Fed weekly financial conditions index. BEA GDP and the EDGAR sample adapters are code-only pending credentials or declared SEC contact. FRED is an index for discovery here. Availability and permitted downstream use are reviewed separately. [Treasury real curve](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_real_yield_curve), [BLS API](https://www.bls.gov/developers/api_signature_v2.htm), [H.10](https://www.federalreserve.gov/releases/h10/current/), [NY Fed](https://markets.newyorkfed.org/static/docs/markets-api.html), [FRED terms](https://fred.stlouisfed.org/legal/).
- For local BEA use, register on the BEA site and configure `GAI_BEA_API_KEY` in the process environment. Configure `GAI_SEC_USER_AGENT` with the operator's organization and contact email for the single-issuer audit sample. The SEC parser retains filing date and selects filings available by the cutoff. Use in model calls and comparison to index-level earnings are disabled. Core PCE, consumption, income, profits and business investment are still pending. [BEA API](https://apps.bea.gov/api/), [SEC APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces), [SEC fair access](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data).

## Model and verification records

Kimi 3.1 Pro completed four development dispatches with 4,140 total reported tokens. Codex reviewed and corrected parsing, permissions, workflow and finance integration locally. A fifth Kimi request returned a planning preamble only, so there is no model code review to credit for that request. No Doubao or DeepSeek dispatch. The 19 runtime model calls reported 60,952 tokens and performed actual tool lookup and independent risk review.

The committee can pass with unresolved scope limitations. Active views remain nullable. The construction step uses review-approved scores and funding, followed by the existing risk gates. A model cannot set weights. Targeted tests validate scoped eligibility, preservation of insufficient evidence, and funded direction. The real end-to-end samples passed without triggering data supplementation. The supplemental path is bounded to allowlisted observations and still needs a live triggered acceptance run. All 144 Python tests passed. The Vite production build passed and local HTTP returned the current HTML and production bundle. The browser access host was unavailable, so interactive visual acceptance remains pending.

Start a private study from this worktree using the project's existing iFinD environment and Kimi endpoint. From the workspace root:

```sh
cd runtime/gai-v22
GAI_PORT=8811 GAI_LICENSED_CACHE=0 GAI_SAVE_DERIVED=0 ../../.venv/bin/python run.py --market
```

The service uses `GAI_KIMI_EP` from the environment. Open `http://127.0.0.1:8811/`. Restricted data remains in memory. Public deployment is outside this checkpoint.
