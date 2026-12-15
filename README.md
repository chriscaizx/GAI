# Global Allocation AI · 1.0
Fudan University · AI Coding in Finance · Fall 2026 · Individual final project

**Founder / student** [Name pending] · **Student ID** [studentID] · **GitHub Repository URL** pending owner authorization, local history included.

## Company, customer and product
An individual investor wants to know how much portfolio risk actually comes from a preferred market, and whether a return goal fits the allowed basket. GAI is a single-user global allocation research desk. It turns a five-year strategic profile into a budget in local currency, compares alternatives, shows the cost of restrictions and records what the research team checked. The owner retains financial judgment and release authority.

![Synthetic market overview](docs/evidence/home.png)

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
1. Review the synthetic monthly ranking. Open Build and choose China, CNY 100,000, Moderate and 12%. Keep Demo selected and optional DeepSeek off. Review the portfolio and the feasibility warning. Change only the target and compare weights.
2. Compare risk shares with money weights, the constrained frontier and the monthly rebalanced 60/40 reference. In Stress edit a regional shock. Compare restrictions by excluding a region in Build.
3. Generate research. Inspect Research events, evidence and risk verdict. Open Saved and export a completed demo as JSON. In Methodology open the separate recorded DeepSeek study. Follow the pause and reuse events.
4. Select only Gold to see an infeasible basket. A failed preview cannot produce a new research run.

## Optional configuration
- **Live model** requires a locally authenticated Volcengine CLI supporting `ve arkcli +chat` and an authorized DeepSeek endpoint in GAI_DEEPSEEK_EP. Opt in on Build with synthetic data. Country, risk tier, simulated metrics, goal category and handoffs may reach Ark. Principal is removed. Calls including retries can cost money. An unavailable service pauses the study. Offline mode uses local rules.
- **Private market** uses `python run.py --market` with IFIND_REFRESH_TOKEN already in the process environment and sufficient rights and quota. Choose iFinD in Build. No automatic synthetic replacement. The refresh populates RAM. Saving derived private analysis requires explicit licensing and GAI_SAVE_DERIVED=1. Market research stays local. Keep exports private. See [setup](docs/data/ifind_setup.md), [tested scope](docs/data/ifind_coverage_report.md) and [license limits](docs/data/data_license_and_limitations.md).
- Run only on your own device. No multi-user isolation. Saved studies contain input amounts in local runtime/runs.sqlite. Keep runtime outside submissions. Never commit credentials or licensed data.

## Architecture and file guide
|Location|Purpose|
|---|---|
|[Company brief and annotated diagrams](docs/company.md)|Product contract, agent team, permissions, workflow, harness and owner gates|
|[Policy](docs/plans/financial_methodology.md), gai/optimizer.py, gai/engine.py|Constraints, return panel analytics, risk and scenarios|
|gai/providers.py, bridge.py, universe.py, data.py|Vendor, FX and public adapters, in-memory routing and validation. [Data dictionary](docs/data/data_dictionary.md)|
|gai/api.py, workflow.py, ark.py, publishing.py|Loopback API, SQLite checkpoints, limited model adapter and evidence-based publication|
|web/src, web/package.json|Builder, navigation, linked charts, history and research workspace|
|skills/SKILL.md, prompts/, AGENTS.md, task.md|Review skill, four role prompts, development policy and resumable status|
|scripts/, tests/, docs/evidence/|Runner utilities, independent tests, synthetic traces and multi-model task packets|

## Verification, recovery and evolution
```sh
python -m pytest -q tests
python -m scripts.proof
git log --oneline
git fsck --full
```

The proof runs in a temporary database. It interrupts before risk and verifies the original financial result and saved roles after recovery. Restarting the app pauses unfinished runs. Use Saved → Open → Research → Resume within the time budget. Start a new run for a blocked or exhausted study. See [independent review and evolution](docs/evidence/REVIEW.md). Optional browser verification requires a running app, Chrome and Playwright available to Node. Run `node scripts/browser.cjs` with NODE_PATH pointing at the external Playwright node_modules directory. This creates a synthetic saved run.

## Limitations and release
All estimates are illustrative. The historical simulation uses current weights in sample and omits trading costs and taxes. No eligibility check, order execution, complete currency look-through, walk-forward results or guarantee. Labels, AI evidence choices and model assumptions require human review. Desktop and emulated narrow screens were tested. Only synthetic data is included for classroom use.

Before formal submission the founder fills in identity, approves any remote and updates the URL if applicable. Rebuild after changes, commit, then run `python -m scripts.package studentID` with the actual student number. The packager checks offline Git history and includes the complete hidden .git directory. No repository creation, publication or deployment is automatic.

### Display update
The current build includes [responsive display fixes and validation](docs/evidence/layout-review.md). Use the loopback URL above. Opening web/dist/index.html directly from disk bypasses the API server.
