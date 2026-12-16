> **Version 2.0** · See [active research workflow, permissions and financial rules](../research20.md) and [verified scope](../evidence/review20.md). The material below documents the retained baseline.

# Observed scope • 2026-12-15 UTC
Authenticated HTTP 200/errorcode 0 and real_time_quotation latest on 300033.SZ. Historical close verified for 300033.SZ, AAPL.O and 0700.HK on 2026-11-24. Skill policy reported five years for historical data and one million historical cells/month. Quotas are account-specific, not license grants. EDB unavailable in policy. edb_service example returned -4318, official error lookup said monthly limit exceeded. No individual EDB series claimed. World Bank annual CPI used instead.

The fund entity lookup mapped these research proxies. Each below returned positive observations in the 2026-11-23 to 25 pilot and passed the common 49-price route, history_data close, USD listing, CPS2 requested, HTTP 200, errorcode 0. Monthly reinvestment fidelity and current tradability NOT_TESTED.

|Code|Research market / asset|Status|
|---|---|---|
|VTI.P|US equity|VERIFIED|
|MCHI.O|China equity|VERIFIED|
|EWU.P|UK equity|VERIFIED|
|EZU.B|Euro area|VERIFIED|
|EWJ.P|Japan|VERIFIED|
|EWC.P|Canada proxy|VERIFIED|
|EMXC.O|Emerging ex China|VERIFIED|
|IEF.O|US Treasury|VERIFIED|
|BWX.P|Non-US government|VERIFIED|
|LQD.P|USD credit|VERIFIED|
|GLD.P|Gold proxy|VERIFIED|
|DBC.P|Commodities|VERIFIED|
|REET.P|Global real estate|VERIFIED|

At 08:15:38 UTC check_market passed US, CN and GB with 14 columns, 48 returns from 2022-11-30 to 2026-11-30, including zero-interest local cash. All three moderate allocations passed sum and volatility checks. Public ECB conversion and World Bank annual inflation available. First warm-up rejected calendar_gap because SampleInterval still yielded 1,023 daily rows in the VTI diagnostic. Keep the last actual observation each month. Estimate about 13,300 historical cells per complete refresh before additional fields or retries. Raw quotes excluded. Rolling five-year limits mean a future run can differ. No separate claims for oil, yield curves or direct iFinD FX pairs.

## 1.1 private verification · 2026-12-15 UTC
Supersedes the 48-return warm-up above. Official iFinD Skill entity resolution and history_data checks included 7–14 December, followed by common monthly checks. Scope is the tested local account only.

|Base|Local equity comparison|Code|Convention|Monthly returns|Rate coverage|
|---|---|---|---|---:|---:|
|China CNY|CSI 300|H00300.CSI|total return|59|58|
|US USD|S&P 500|SPTR500N.GI|net total return|59|59|
|UK GBP|FTSE 100|UKX.FS|price|59|59|

All 13 ETF series plus local cash aligned from 2021-12-31 to 2026-11-30. Last daily observation 2026-12-14. Manual update completed 2026-12-15 14:09:24 UTC. Simulation supports 12, 36 and Max 59 months. Rolling supports 12 and Max 23. No verified ten-year common real series, including the benchmarks, in this build. [EMXC issuer](https://www.ishares.com/us/products/288504/EMXC) dates inception to July 2017. [FRED S&P 500](https://fred.stlouisfed.org/series/sp500/index.html) offers ten-year price history without dividends. We did not splice it to a net return series. ETF CPS2 dividend treatment is unconfirmed. Avoid excess-return conclusions.

The 16 instrument close series imply roughly 20,000 historical cells for a cold five-year initialization and order 100–160 for a typical same-week overlapping refresh, before retries or other fields. These are sizing estimates. No usage ledger obtained. Monitor account quota. No dedicated China or UK government fund or investable local money-market series approved. A short China bond index probe alone cannot establish investability.
