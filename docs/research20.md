# GAI 2.0 · Investment committee operating manual

## Mandate and decision rights
The founder owns financial policy, data rights, expenditure and release. A household compares a neutral strategic mix with a conditional research tilt, challenges the assumptions and reviews monetary downside. No order execution or suitability certification. Quality depends on traceable evidence, constrained decisions and honest abstention. The existing four-role Workspace and historical analytics remain the 1.1 baseline.

## Research organization and annotated workflow
```mermaid
flowchart TD
 I[Investor profile and permissions] --> V{Request and snapshot gate}
 V --> C[CIO plans two research briefs]
 C --> M[Macro native lookup]
 C --> A[Assets native lookup]
 M --> E[Allowlisted public observations with IDs]
 A --> E
 E --> G[Macro regime and scenarios]
 G --> F[Asset and regional judgments read macro]
 F --> J{CIO committee checks score map and cycle}
 J -->|Revision invalidates downstream work| G
 J -->|Asset correction| F
 J -->|Approved scores| S[Strategist chooses intensity and requests optimization]
 P[Local iFinD or labeled simulation] --> Q[Constrained strategic and tactical sizing]
 S --> Q
 Q --> B{Local portfolio and loss gates}
 B -->|Pass| R{Isolated risk decision}
 R -->|Mandate repair| S
 R -->|Research repair| F
 R -->|Pass| W[CIO interpretation]
 W --> D{Evidence freshness and frozen candidate digest}
 D -->|Valid| H[Desk, frozen study and permitted export]
 B -->|Fail| X[Block and preserve audit]
 R -->|Veto or exhausted| X
```

The controller alone writes state. Planner–executor delegation separates the brief and research. The two native selection calls run concurrently. Indicator requests are combined before interpretation. The asset analyst reads validated macro output. Reviews can invalidate a dependency suffix. All financial facts and dollar losses are computed in Python. The writer has no field capable of replacing a weight.

|Worker|Input, skill and authority|Contract and checks|
|---|---|---|
|Chief Economist / CIO|Sanitized profile → plan. Then review observations and both reports. Finally reconcile the independent review.|Plan, Committee and Report in three distinct requests. A pass must confirm the full score map and cycle exactly. Disagreement requires a revision.|
|Global Macro|Plan and lookup of employment, CPI, funds rate and currency proxies. Assess cross-market transmission and missing evidence.|Macro with cycle, drivers, country scope, policy, alternatives and evidence. Separate observation from conditional judgment.|
|Multi-Asset|Lookup nominal and real yields, broad dollar and WTI. Use macro in valuation, financing, duration, supply and risk analysis.|Book containing every class and eligible regional view, catalysts, invalidation and limitations. Scores −2 to +2.|
|Portfolio Strategist|Mandate, approved scores and previous repair where applicable.|Strategy requests optimize with full, half or neutral intensity. Never supplies weights.|
|Independent Risk|Fresh context with current public research and policy. Synthetic studies include simulated exposures, volatility, HHI and forward stress. Private numerical risks are checked locally only.|Verdict PASS, REVISE or BLOCKED. Findings identify owner, evidence and repair. Cannot mutate the optimizer.|

Runtime skills are Markdown in skills/desk loaded per request by gai/desk/roles.py. Stage-specific system prompts and Pydantic contracts in contracts.py take precedence over general skill descriptions. Ark via ve arkcli +chat returns actual function calls for analyst lookup. Only fixed tool files and locally defined FRED codes are accepted. No arbitrary web text, file, shell or general proxy. Model version, token count, input, instruction and response digests are recorded. No hidden reasoning is retained. Development outputs use separate scripts/dispatch.py packets.

## Harness and data
API base /api/research/runs accepts POST with the baseline mandate and decimal liquidity, reserve and optional loss. GET lists summaries. GET /{id} returns status, checkpoints and any published result. /events and /result are read-only. POST /cancel and /resume require JSON. Only one active study per process. Cancellation waits for the in-flight step. The two selection requests may both finish. Timeout 120s per model call. Native tool requests are limited to the two role catalogs. One model retry per regular structured handoff. Repair cap three per review stage. Default 24 model attempts and 1800s measured from creation, configurable by GAI_MAX_CALLS and GAI_SECONDS up to 40 and 3600. Expired, blocked and cancelled studies require a new request. No monetary spending quota across runs.

One-hour in-process cache for public observations only. No old investment judgment is reused for another investor. Source policy, observations, previous dates and retrieval timestamps are captured. Daily comparisons use twenty earlier observations, monthly comparisons one. Freshness limits are 16 and 85 days from observation respectively. Unknown release timestamps stay null. These are current-vintage comparisons, unsuitable for historical point-in-time reconstruction. US federal series via [FRED](https://fred.stlouisfed.org/) include [CPI](https://fred.stlouisfed.org/series/CPIAUCSL), [unemployment](https://fred.stlouisfed.org/series/UNRATE), [real yields](https://fred.stlouisfed.org/series/DFII10), [Treasury yields](https://fred.stlouisfed.org/series/DGS10), [oil](https://fred.stlouisfed.org/series/DCOILWTICO) and dollar pairs. Only numeric public observations and metadata go into the model. Release and redistribution conditions must be rechecked before wider use.

Raw capital is excluded from prompts. A country, horizon, tier, basket, exclusion list, goal band and requirement flags are sent. Simulated studies additionally expose simulated ratios and a reserve fraction. No vendor observations or vendor-derived returns, weights or losses enter the model. Private records stay in process memory unless separately permitted via GAI_SAVE_DERIVED. Durable records are atomic local JSON under runtime/desk or runtime/desk-market. An interrupted durable run becomes paused at startup. Changed case hashes prohibit resume. For private continuity after refresh or restart, start a new study if the exact case is unavailable. Hashes detect accidental changes, not hostile tampering.

## Financial rules
1. Use the 36-month 1.1 baseline and same masks. Horizon multiplies the tier volatility cap by 0.70, 0.85, 1 or 1. Cash floors when available are the maximum of reserve, near-term liquidity and a policy minimum of 10%, 5%, 0% or 0%. CN and GB add 3 percentage points to that policy minimum and redirect 3% of the baseline noncash balance to local cash before projection, given missing dedicated local duration proxies. Explicit cash needs without eligible cash fail. Cash has zero nominal return in market mode. Goal-aware retains its shortfall penalty.
2. Relative ratings run from strong underweight to strong overweight. Low confidence scales scores by 0.25. Two distinct evidence IDs earn at most Medium (0.65) at class level. Regional judgments remain Low. High is reserved for broader evidence. These are heuristic discounts, not statistical probabilities. No strong rating is required. Only committee-approved scores and strategist intensity affect sizing.
3. Each scaled class step requests 2 percentage points. Within equity, regional steps request 0.5 points. Match buyers and sellers, with neutral funding when needed. Preserve zero sleeves. Clip positions at 3 points from strategic, class changes at 4 points and one-sided movement at 6 points. Scale the feasible direction down with bisection under existing limits. A binding floor or basket can neutralize a view.
4. Allocate cents by largest remainders. Illustrative tickets are USD 50, GBP 40 and CNY 350. Shift eligible tiny positions to local cash only after risk checks, within a 3 point implementation tolerance. These are research assumptions. Fractional holdings, zero fees and no actual lot rules. Recheck capital and risk after rounding. The optional loss limit tests the largest loss across forward scenarios on implemented holdings. A blank field sets no loss limit. Historical simulation stays in the separate quantitative workspace and cannot veto a recommendation. Older archived runs retain their original policy.
5. The approved cycle changes illustrative base shocks. Bull, bear and stress use fixed educational assumptions in mapping.py. Government return uses assumed 3% carry minus six times yield change. Credit uses 4% minus five times the sum of rate and spread changes. FX flat, cash zero, no assigned probabilities. Analyst narratives are qualitative. The stress table is a separate conditional calculation on implementation weights. A source-tagged building-block CMA interface in cma.py rejects incomplete inputs. It is experimental and does not replace the historical estimator until assumptions are available. No AI view is backfilled into the historical baseline.

## Outstanding research limits
No verified dedicated CNY or GBP government ETF, real money-market implementation, direct issuer earnings feed, live credit spread curve, local fiscal documents or broad international fundamentals. Exposures and FX hedging are proxy-level. The seven classes and equity regions retain the baseline universe. Some optimizer and stress paths depend on registry order. Missing series restrict inference. Pydantic, citation existence, selected direction checks and independent review cannot establish every economic claim. Research expires upon changed evidence and the display flags a 30-day review horizon within the 12-month outlook.
