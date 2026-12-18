# Financial Methodology

## Mandate and strategic reference

China and US mandates use CNY and USD respectively. The selected five-class basket, exclusions, risk tier, liquidity and horizon enter the constrained local optimizer. The strategic reference is an explicit policy anchor, projected to feasible constraints. The historical estimator works with 36 monthly observations; covariance and expected returns are input estimates, not precise forecasts.

## AI research and tactical views

Macro and asset analysts formulate evidence-based public-source queries and discuss policy, growth, inflation and risk transmission. Asset views are scoped to the supplied evidence and proxies. A numeric tactical score (underweight −1, neutral 0, overweight +1) represents research judgment relative to a strategic mix; null is Not Rated. Confidence is an evidence-based research label without statistical probability. The strategist proposes class weights after reading macro and asset research.

## Portfolio construction

The optimizer translates the proposed class mix into eligible proxy holdings while respecting position/class boundaries, the horizon/risk-tier volatility cap, cash floors and exclusions. The constrained SciPy SLSQP calculation preserves nonnegative weights summing to one. The implementation step rounds monetary amounts and may retain small residual cash; all amounts reconcile to capital. A requested loss tolerance is checked against the configured illustrative implementation scenarios. The actual holdings are the authoritative input for portfolio display and local risk measurements. The requested target return is tested against an estimated feasible maximum; achieving the target is not guaranteed.

## Risk and scenarios

Local calculations provide annualized volatility, concentration and scenario outcomes with transparent assumptions. The Investment Risk Analyst contextualizes actual public/synthetic portfolio facts, key uncertainties, downside scenarios and monitoring variables. Local rule-generated risks are clearly marked when AI analysis cannot finish. Hard financial checks remain required for delivery. The report discusses risk factors without a subjective approval gate.

## Data sources and scope

The homepage uses local iFinD daily adjusted-close ETF proxies when the operator possesses appropriate rights. A separate public market provider supplies official ECB FX and US Treasury yield observations; the cash reference is a yield, not actual money-market fund performance. Observation/retrieval timestamps, basis and stale/missing labels are visible. The homepage feed never changes study snapshots.

The default course demo uses fixed synthetic price and risk history through December 2025, clearly marked as illustrative, while model researchers can use contemporaneous official public releases. Two archived China/US examples preserve the genuine research date and model receipts. Private market mode is separately authorized and handles licensed numerical observations locally. iFinD distribution and external AI processing permission are not assumed.

Proxy listing currency does not establish economic currency exposure. Current public-source research is limited and may lack valuations, holdings and geographic fundamentals. Full forward CMAs, complete geographic look-through, security eligibility, executable trading costs and validated current-opinion backtests are not claimed.
