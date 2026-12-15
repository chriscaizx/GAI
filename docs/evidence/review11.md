# 1.1 independent review · 15 December 2026

Baseline 84369f4 is preserved. Compare with git diff 84369f4..HEAD. This review covers the single-operator release. No claim of production readiness or superior returns.

|1.0 observation|1.1 intervention|Evidence and boundary|
|---|---|---|
|Fixed short synthetic history and monthly headline|Separate 156-month fixture, private daily observations, four rolling intervals|[Coverage](../data/ifind_coverage_report.md). Demo daily paths are simulated bridges.|
|Startup-only loading|Single-writer daily poll, manual update, optional versioned archive|Private cold load at 14:08:17 UTC. Non-JSON POST rejected with 415. JSON POST returned 200 at 14:09:24, observation 2026-12-14 unchanged, all three hashes changed. Cross-day schedule and archive replay exercised with fixtures only.|
|One comparator, retrospective returns|Local reference plus global 60/40, window reset, monthly walk|No backfill. tests/test_math11.py changes return 56 and checks first 20 decisions are identical, including the decision before that return. No point-in-time vendor vintage guarantee.|
|Target only evaluated|Keep strategic, add shortfall optimization|For all three bases on synthetic Moderate without Japan, 0 goal reproduces strategic. 12% lifts estimate while remaining below target and at or below estimated maximum. 14% cap, zero Japan and 10,000,007 cents checked.|
|Constant cash could receive estimated variance|Exclude constant series before shrinkage|Flat series has zero risk. Comparator Sharpe unavailable for incomplete local rates.|
|Broad proxy labels|Registry, exposure and limitations panel|Canada, euro area, China broad, USD IG clarified. Remaining positional mappings require coordinated change.|
|Workflow context limited|Breadth, policy deviations, main variance driver, horizon and caution triggers|[Local](study11-local.json), [live synthetic](study11-live.json). Independent veto retained.|
|Small-screen data density|Mobile cards and split rows|320 and 360px hidden table overflow of 420px reproduced, repaired and rescanned.|

## Worker review and recovery
19 DeepSeek and 5 Doubao development completions. Locally verified 24 SHA-256 digests against the returned text before packaging. Requests and metadata in jobs/v11* and jobs/ui11*. Completion records indicate generation only. DeepSeek supplied policy, storage, merge, rolling evaluation, research, hooks and tests. Doubao supplied market, history, policy controls, insights and table repair. Codex integrated provider, credentials, API, React state and gates, corrected and tested drafts. No external worker received restricted data. Rejected flawed cross-column scaling, lag and momentum calculations (v11fix.txt). Independently corrected scalar abs, frame ordering and mobile details. A prior stale reference failed the study gate ([failure](study11-rejected.json)). After correction the controlled pause before risk reused both preceding roles. Four live synthetic calls are separate from development completions. [Shadow experiment](strategies11.txt) failed its adoption criterion across three simulated walks. Momentum remains research only.

## Repeatable checks
Run python -m pytest -qs tests. Original 31 retained. 51 passed with three framework deprecation warnings. The original strategic grid covers 917 feasible and 226 infeasible cases. See tests/test_math11.py for independent window math, late perturbations, goal and cash, tests/test_daily.py for FX calendar inputs, revision overlap, refresh failures, tick limits and archive reconstruction. Vite and TypeScript build passed with a large bundle warning.

With Chrome and Playwright available to Node and runtime/ present, run node scripts/browser.cjs and node scripts/layout.cjs against Demo on 8765. For authorized private service on 8766 also run node scripts/interaction11.cjs. [Outputs](browser11.txt). Desktop and mobile matched all available window dates and seven metric rows per series. Max windows also compared rendered SVG vertices for NAV and drawdown to within 0.3 pixels after scale conversion. Covered rapid country changes, goal and short horizon, ranking, filtering, private save restriction, error, research and export. Layout scans cover 33 states, not arbitrary devices. No latency certification, real-money validation or multi-user testing.

[Overview](v11home.png) · [Inputs](v11build.png) · [Summary](v11summary.png) · [Analytics](v11history.png) · [Mobile](v11mobile.png). Screenshots use simulated inputs only.
