# GAI 2.1 Technical Note

## Purpose and scope

This note documents how GAI 2.1 presents strategic and tactical views. It makes no claims of new capabilities beyond describing the construction and presentation conventions. Nothing here is financial advice.

## Key distinctions

**Historical mean or shrinkage prior versus hypothetical CMA.** The 36 month annualized historical mean is an input or reference, not a forecast. Where a shrinkage strategic prior is used, it is explicitly labelled as a prior. A hypothetical long-term capital market assumption is illustrative. The two must never be blended or presented as interchangeable. Any display must name which is shown and its horizon.

**Strategic neutral versus 6–12 month research tilt.** The strategic neutral portfolio is the baseline allocation. A 6–12 month research tilt is an overlay expressing shorter-horizon views. Tilts are shown separately from the neutral weights and should reconcile back to neutral. They are not a redefinition of the strategic portfolio.

**Illustrative stress versus historical performance.** Stress scenarios are hypothetical shocks applied to the portfolio. They are not backtests of realized history. Historical performance, where shown, is labelled with its actual period and is distinct from any stress illustration.

**Zero cash versus prior rate reference.** Cash may be modeled at zero return in certain illustrations. Where a prior or reference rate is displayed alongside, the distinction must be explicit so a zero-cash assumption is not misread as a rate forecast.

**Proxy is not tradability.** A proxy series used to represent an asset class is a modeling convenience. Its use does not imply the class is directly tradable at that proxy's liquidity, cost, or accessibility.

## Table: forward building blocks by asset class

| Class | Forward building block | Required fields | Sources | Missing-data rule |
|---|---|---|---|---|
| Equity | Expected return and volatility inputs | Horizon, currency, valuation basis, risk premium assumption | Index and fundamental data providers named at build time | Hold prior input and flag as stale if no fresh observation within the defined window |
| Government | Yield curve and duration inputs | Curve date, tenor set, duration, currency | Sovereign curve data named at build time | Use last valid curve and flag |
| Credit | Spread and default assumptions | Spread series, rating bucket, duration, recovery assumption | Credit index and rating data named at build time | Use last valid spread and flag |
| Gold | Return and volatility inputs | Price series, currency, horizon | Price data provider named at build time | Use last valid observation and flag |
| Commodities | Return and volatility inputs | Index definition, roll convention, horizon | Commodity index provider named at build time | Use last valid observation and flag |
| REITs | Return and volatility inputs | Index definition, currency, horizon | REIT index provider named at build time | Use last valid observation and flag |
| Cash | Reference rate and zero-cash convention | Rate series or explicit zero assumption, currency | Rate provider named at build time | Use last valid rate and flag zero-cash assumption separately |

No source names are asserted here. Each build must record the actual provider used.

## Missing-data rule

When a required field is missing, retain the last valid value, mark it stale with its as-of date, and surface the flag in output. Do not silently substitute a different prior. Do not mix a historical mean into a hypothetical CMA field.

## Proposed CMA checks for future implementation

- Weights sum to one within tolerance and remain non-negative under the long-only mandate.
- Strategic neutral plus research tilt reconciles to reported weights within a stated tolerance.
- Expected return is a weighted sum of class building blocks with no double counting of the overlay.
- Volatility check: portfolio variance equals the weighted covariance form, and the result is non-negative.
- Stress outputs are recomputed from stated shocks and must match the displayed loss or gain.
- Cash at zero is verified as an explicit assumption and separated from any prior rate reference.
- Horizon labels on every input are consistent with the view being shown.
- Proxy series are flagged wherever a class is not directly tradable at that proxy.
