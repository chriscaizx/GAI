# Global Allocation AI · 1.1
Fudan University · AI Coding in Finance · Fall 2026 · Individual final project

**Founder / student** [Name pending] · **Student ID** [studentID] · **GitHub Repository URL** pending owner authorization, local history included.

## Company, customer and product
An individual investor wants to know how much portfolio risk actually comes from a preferred market, and whether a return goal fits the allowed basket. GAI is a single-user global allocation research desk. It turns a profile with a 1, 3, 5 or 10+ year horizon into a budget in local currency, compares alternatives, shows the cost of restrictions and records what the research team checked. The owner retains financial judgment and release authority.

![Synthetic market overview](docs/evidence/v11home.png)

## Setup and run
Use the extracted ACF directory as your working directory. Tested on macOS with Python 3.13. Install Python dependencies once. The course ZIP includes built web assets. No API account, Node installation or internet connection is needed for subsequent offline demo runs.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Open [the local desk](http://127.0.0.1:8765/). Stop with Ctrl+C. From Git or after web edits, install Node 22+ and run these before starting Python.

```sh
npm --prefix web ci
npm --prefix web run build
```

Python dependencies include FastAPI, Pydantic, Uvicorn, NumPy, pandas, SciPy, scikit-learn, requests and test tools. Web uses React, TypeScript, Vite, ECharts, Lucide and local CSS. See requirements.txt and web/package-lock.json.

## Three-minute demonstration
1. Review the synthetic rolling ranking and switch 1W to 1Y. Open Build and choose China, CNY 100,000, Conservative, Goal-aware and 12%. Keep Demo selected and optional DeepSeek off. Review the portfolio and the feasibility warning. Change only the target and compare weights. Switch to Strategic to isolate target effects. Default Conservative keeps the example below the risk veto threshold. Higher-risk studies may be blocked.
2. Compare risk shares with money weights, the constrained frontier and the local equity index and monthly 60/40 in Analytics. Compare current weights with the walk-forward on 1Y and 10Y synthetic windows. In Stress edit a regional shock. Compare restrictions by excluding a region in Build.
3. Generate research. Inspect Research events, evidence and risk verdict. Open Saved and export a completed demo as JSON. In Methodology open the separate recorded DeepSeek study. Follow the pause and reuse events.
4. Select only Gold to see an infeasible basket. A failed preview cannot produce a new research run.

## Optional configuration
- **Live model** requires a locally authenticated Volcengine CLI supporting `ve arkcli +chat` and an authorized DeepSeek endpoint in GAI_DEEPSEEK_EP. Opt in on Build with synthetic data. Country, risk tier, simulated metrics, goal category and handoffs may reach Ark. Principal is removed. Calls including retries can cost money. An unavailable service pauses the study. Offline mode uses local rules.
- **Private market** uses `python run.py --market` with IFIND_REFRESH_TOKEN already in the process environment and sufficient rights and quota. This starts in private mode. Refresh on Overview. To keep both services open use GAI_PORT=8766 python run.py --market on a second port. No automatic synthetic replacement. The refresh populates RAM at startup and daily. Raw SQLite archives require separate rights and GAI_LICENSED_CACHE=1. Saving derived private analysis requires explicit licensing and GAI_SAVE_DERIVED=1. Market research stays local. Keep exports private. See [setup](docs/data/ifind_setup.md), [tested scope](docs/data/ifind_coverage_report.md) and [license limits](docs/data/data_license_and_limitations.md).
- Run only on your own device. No multi-user isolation. Saved studies contain input amounts in local runtime/runs.sqlite. Keep runtime outside submissions. Never commit credentials or licensed data.

## Architecture and file guide
|Location|Purpose|
|---|---|
|[Company brief and annotated diagrams](docs/company.md)|Product contract, agent team, permissions, workflow, harness and owner gates|
|[Policy](docs/plans/financial_methodology.md), gai/optimizer.py, policy.py, history.py, engine.py|Constraints, return panel analytics, risk and scenarios|
|gai/providers.py, daily.py, increment.py, bookstore.py, pulse.py, registry.py|Vendor, FX and public adapters, in-memory routing and validation. [Data dictionary](docs/data/data_dictionary.md)|
|gai/api.py, workflow.py, ark.py, publishing.py|Loopback API, SQLite checkpoints, limited model adapter and evidence-based publication|
|web/src, web/package.json|Builder, navigation, linked charts, history and research workspace|
|skills/SKILL.md, prompts/, AGENTS.md, task.md|Review skill, four role prompts, development policy and resumable status|
|scripts/, tests/, docs/evidence/|Runner utilities, independent tests, synthetic traces and multi-model task packets|

## Verification, recovery and evolution
```sh
python -m pytest -q tests
python -m scripts.proof
python -m scripts.compare11
git log --oneline
git fsck --full
```

The proof runs in a temporary database. It interrupts before risk and verifies the original financial result and saved roles after recovery. Restarting the app pauses unfinished runs. Use Saved → Open → Research → Resume within the time budget. Start a new run for a blocked or exhausted study. See [1.1 review, screenshots and evolution](docs/evidence/review11.md) and [1.0 baseline](docs/evidence/REVIEW.md). Optional browser verification requires a running app, Chrome and Playwright available to Node. Run `node scripts/browser.cjs` with NODE_PATH pointing at the external Playwright node_modules directory. This creates a synthetic saved run.

## Limitations and release
All estimates are illustrative. Private history was 59 months at review, yielding 23 walk-forward months. Reinvestment conventions differ across indices. Ten-year windows are simulated only. The historical simulation uses current weights in sample and omits trading costs and taxes. No eligibility check, order execution, complete currency look-through, point-in-time vintage archive or guarantee. Labels, AI evidence choices and model assumptions require human review. Desktop and emulated narrow screens were tested. Only synthetic data is included for classroom use.

Before formal submission the founder fills in identity, approves any remote and updates the URL if applicable. Rebuild after changes, commit, then run `python -m scripts.package studentID` with the actual student number. The packager checks offline Git history and includes the complete hidden .git directory. No repository creation, publication or deployment is automatic.

### Display update
The current build includes [responsive display fixes and validation](docs/evidence/layout-review.md). Use the loopback URL above. Opening web/dist/index.html directly from disk bypasses the API server.
