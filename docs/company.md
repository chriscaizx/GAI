# Company and product brief · 2.0
GAI provides individual investors with a committee opinion, an implementable research estimate, risk challenges and an evidence ledger. An investor can ask how public evidence changed a neutral allocation, what constrained it, what could invalidate the view and how much a stress could cost. Financial judgment, data rights and investment action remain human decisions.

> **Version 2.0** · See [active research workflow, permissions and financial rules](research20.md) and [verified scope](evidence/review20.md). The material below documents the retained baseline.

# Company and product brief
GAI serves self-directed global investors who can specify a budget and risk tier but lack a repeatable way to compare country exposure, downside and return assumptions. The product delivers an allocation study and an auditable decision record. A customer can challenge an assumption, change the allowed universe and compare again. Evaluate usefulness through exact budget reconciliation, policy feasibility, traceable sources, measurable stress impacts, intelligible failure states and reproducible recovery. No trading mandate.

## Team and authority
```mermaid
flowchart TD
 O[Founder: approves policy, data rights, cost and release] --> H[Controller: only writer and tool router]
 I[Investor: mandate and exclusions] --> H
 H --> M[Market: rank evidence]
 M -->|dated context| S[Strategy: connect policy to holdings]
 H -->|fresh isolated facts| R[Risk: independent challenge]
 S --> W[Writer: reconcile handoffs]
 R -->|checked verdict| W
 M --> W
 W -->|draft and evidence| H
 H -->|computed facts and review record| O
```

Each role uses its own prompt in prompts/, a separate DeepSeek call for opt-in synthetic studies or a deterministic substitute. Available knowledge is limited to the supplied JSON. No direct shell, credential, network, broker, database or portfolio-edit access. The review checklist in skills/SKILL.md is for the supervisor. The official iFinD skill is a local development lookup tool. The executable provider uses fixed queries.

|Role|Inputs and skill|Output and recipient|
|---|---|---|
|Market|As-of date, source, last returns, correlations and shock assumptions. Identify leadership and weakness.|Text and evidence keys to strategy and writer|
|Strategy|Market draft, constraints represented by risk tier and computed result, peers, reference and frontier. Explain allocations.|Policy interpretation and selected facts to writer|
|Risk|Weights, variance shares, HHI, diversification, drawdown, volatility, shocks and mandatory policy verdict. No earlier prose.|Independent challenge, evidence and verdict to controller, then writer if permitted|
|Writer|Prior notes, checked result, warnings and categorical goal test. Prioritize caveats.|Draft and evidence to restricted renderer|

## Annotated workflow
```mermaid
flowchart TD
 A[Profile] -->|validate request| B{Source choice}
 B -->|Demo| C[Fixed synthetic factors]
 B -->|Authorized market| D[Daily iFinD and ECB FX to month ends]
 D -->|gap| X[Stop with reason]
 C --> E[Validate dated base returns and hash]
 D --> E
 E --> F[Estimate 36 months, solve policy and replay history]
 F -->|invalid| X
 F -->|preview accepted by user| G[Freeze result and save run]
 G --> H[Market then strategy then isolated risk then report]
 H -->|schema or evidence failure| J{Attempt left?}
 J -->|yes, retry current role| H
 J -->|no or risk veto| X
 H -->|transport or restart| P[Pause and preserve prior roles]
 P -->|resume with same hash| H
 H -->|each valid role| K[SQLite checkpoint and audit]
 K -->|all complete| L[Render selected facts and allow demo export]
 L --> U[Human review and acceptance]
```

## Controller and contracts
A single FastAPI process serves the compiled UI and handles POST /api/preview and /api/runs. Both accept country US/CN/GB, capital in local units, target as a decimal, risk tier, classes, excluded equity IDs in exclude, mode demo/market and ai boolean, with method strategic/goal, estimator shrink/mean and horizon 1/3/5/10. Preview is stateless. Run creation recomputes the case and checkpoints before background execution. GET /api/market returns the four rolling returns per asset and metadata. POST /api/refresh requests a bounded private update. Dashboard previews include current-weight simulations and rolling decisions against local and global comparisons. GET /api/runs lists local history. GET /api/runs/{id} returns status, events, reports, frozen analysis z and error. POST /api/runs/{id}/resume continues a paused study.

Weights pass numerical gates before AI. Fresh role contexts prevent the strategist from steering the risk verdict. Drawdown below −40% blocks, below −25% or annual volatility above 18% triggers caution, otherwise clear. These prototype thresholds and all policy changes belong to the owner. The harness checks paths and structure, limits replies to 350 output tokens, times out calls after 60 seconds and checks a 600-second run budget before attempts. Two attempts per role, global ceiling 12, effectively at most eight calls. The budget persists across resume. Role failures never override financial constraints. Hash comparison detects accidental changes and does not authenticate a malicious database.

Development uses a separate planner–executor loop. Codex routes functional tasks to DeepSeek and visual tasks to Doubao, reviews output before local execution, and records repairs and independent tests. See [review](evidence/REVIEW.md). Only the owner authorizes data redistribution, deployment, real customer use or expenditure beyond approved access.
