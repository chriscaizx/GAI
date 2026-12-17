# Global Allocation AI · Five-Asset 1.0
Fudan University · AI Coding in Finance · Fall 2026 · Individual final project

**Founder / student** [Name pending] · **Student ID** [studentID] · **GitHub Repository URL** pending owner authorization, local history included.

For Research Desk routing, set `GAI_COZE_EP` to your authorized Coze 2.2 Turbo endpoint. Set `GAI_ARK_PRIMARY=coze` to use Coze first when both it and `GAI_KIMI_EP` are configured. The receipt records the returned model and any failed route attempted during that call.

An operator may set `GAI_REVIEWED_EVIDENCE_FILE` to a private JSON file containing approved public observations. Each row must give `id`, `status=observed`, `provenance=MANUAL_VERIFIED`, `source`, `url`, `rightsUrl`, `value`, `unit`, `frequency`, ISO `date`, `releaseDate` and `expires`, UTC `retrieved`, and `permission=public research`. Only use observations the operator has verified at their source and cleared for processing by the external research model. The allowed series and units are defined in [reviewed_evidence.py](gai/desk/reviewed_evidence.py). Include both `previous` and `previousDate` when a comparable prior observation is available.

## 3.0 autonomous research

New Research Desk studies use the 3.0 flow. The macro and asset researchers formulate their own queries, and the backend searches live public publisher feeds and approved public data. The results include dated source records. Ark's separately provisioned search plugin is not required. The five-agent flow uses the existing Ark model router and allows one revision after independent risk review.

Configure `GAI_COZE_EP` or `GAI_KIMI_EP` in your local shell. From this worktree:

```sh
GAI_ARK_PRIMARY=coze GAI_PORT=8817 ../../.venv/bin/python run.py
```

Open `http://127.0.0.1:8817/`. Demo uses real public research and simulated portfolio history. Add `--market` only with a configured iFinD token and local market-data permission. Research can proceed when market history is unavailable, with allocation withheld until the local risk checks have a verified history. `GAI_RESEARCH_VERSION=2.2-five-asset` selects the prior desk for comparison.

For a paused study, use **Resume** in the Research Desk to continue from the saved stage. A changed portfolio or outdated research requires a fresh study. Ark defaults to 60 seconds for planning and search, 120 for macro, strategy and final reporting, and 180 for asset and risk review. Override individual stages with `GAI_ARK_TIMEOUT_<STAGE>` using `PLAN`, `SEARCH`, `MACRO`, `ASSETS`, `STRATEGIST`, `RISK` or `REPORT`. Retries and configured fallback routes share the run budget. Public search indexes selected official publishers.

## Course demo and local acceptance

The bundled World Bank Pink Sheet snapshot includes the gold spot monthly average, the broad commodity index, and its energy, agriculture, and metals and minerals subindices. It uses October and November 2026 observations from the December 2 release. It expires on January 4, 2027. Replace expired data through the reviewed evidence file. The commodity indices describe prices in USD rather than returns earned by a fund. [World Bank Commodity Markets](https://www.worldbank.org/en/research/commodity-markets) · [Dataset use terms](https://data.worldbank.org/summary-terms-of-use).

From the 2.2 worktree, set `GAI_COZE_EP` in your local shell and run:

```sh
GAI_ARK_PRIMARY=coze GAI_PORT=8813 ../../.venv/bin/python run.py
```

Open `http://127.0.0.1:8813/`. The demo uses simulated portfolio histories and approved public research observations. In a second terminal, use `../../.venv/bin/python scripts/check_research_runs.py --port 8813 --mode demo` to submit both illustrative profiles and print compact run receipts.

For private-market acceptance, set the authorized iFinD refresh token and Coze endpoint in your local environment. Run from the same worktree:

```sh
GAI_ARK_PRIMARY=coze GAI_PORT=8812 GAI_LICENSED_CACHE=0 GAI_SAVE_DERIVED=0 ../../.venv/bin/python run.py --market
```

Then run `../../.venv/bin/python scripts/check_research_runs.py --port 8812 --mode market` in a second terminal. Use a free local port if another instance is running. The script checks the mode, submits CN and US samples, and reports ratings, model calls, risk results and funding status without printing raw vendor observations or target weights.

## Five-Asset 1.0
New studies support China (CNY) and United States (USD) and five allocation classes. Archived UK reports and global sleeves retain their original definitions. See the [implementation](docs/GAI_FIVE_ASSET_IMPLEMENTATION.md), [data provider](docs/GAI_DATA_PROVIDER_GUIDE.md), [workflow](docs/GAI_AGENT_WORKFLOW_V1.md), and [acceptance](docs/GAI_IMPLEMENTATION_ACCEPTANCE.md). Public AI evidence display remains disabled pending authorization. Historical setup and evidence links below refer to earlier checkpoints.

## Company, customer and product
An individual investor wants to know how much portfolio risk actually comes from a preferred market, and whether a return goal fits the allowed basket. GAI is a single-user global allocation research desk. It turns a profile with a 1, 3, 5 or 10+ year horizon into a budget in local currency, compares alternatives, shows the cost of restrictions and records what the research team checked. The owner retains financial judgment and release authority.

**Local 2.1 review build.** Start Your Allocation Analysis → investor profile → AI Research Desk → verified results. Saved studies and methodology are secondary. See [architecture and feed boundaries](docs/research21.md) and [acceptance evidence](docs/evidence/gai21/review.md).

## Research-driven advisor
Five separately called model roles now research public indicators before tactical sizing. Set `GAI_KIMI_EP` to an authorized Volcengine Ark Kimi 3.1 Pro endpoint for research. Quantitative comparison is inside results. Read the [committee manual and graph](docs/research20.md) and [release review](docs/evidence/review20.md). The [archived report](docs/evidence/gai20_runtime/replay.json) uses simulated returns and a historical set of public indicators.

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

## Using 2.1

Build the frontend before first launch. Choose one backend command.

- `python run.py` uses simulated returns. Without a model endpoint use Open archived replay (frozen) from the profile. The fixed study does not respond to profile edits.
- `GAI_PUBLIC_FEED=1 GAI_PORT=8793 python run.py` serves the dynamic overview on [localhost](http://127.0.0.1:8793). This does not change the simulated optimization panel. Configure the model separately to conduct fresh public research.
- `python run.py --market` enables private iFinD refresh with backend IFIND_REFRESH_TOKEN. Use only on the authorized local machine. Keep licensed cache disabled unless authorized. The homepage Market pulse then shows the latest available trading-day observations from iFinD instead of the 2025-12-31 synthetic panel.
- Open quantitative comparison inside results. Historical simulation is optional. Current research does not become a historical signal.
- **AI research**. Authenticate the local ve arkcli CLI with your own approved endpoint. Provide `GAI_KIMI_EP` through the backend environment. The endpoint must support instructions and native function tools and return `kimi-k3-1-pro-261024`. Start python run.py for public research with simulated portfolio risk or GAI_PORT=8766 python run.py --market for authorized private market risk. The latter requires IFIND_REFRESH_TOKEN. Open [private mode](http://127.0.0.1:8766/). Pick Build → AI research desk → Advanced preferences → Start AI research. A submission incurs model usage. A configured desk defaults to live research. No silent fallback.

The desk polls every 1.5 seconds. Reload to recover the selected ID or reopen a study. Check status after a network error. Cancel takes effect after the in-flight step. Resume applies to paused runs with the same snapshot and remaining budget. A blocked or expired run requires a fresh study. Private results are memory-only by default. Credentials and raw capital stay off the model boundary. The archive contains only the educational fixture, public metadata and redacted receipts.

## Optional configuration
- **Legacy Workspace model** requires a locally authenticated Volcengine CLI supporting `ve arkcli +chat` and an authorized endpoint in GAI_KIMI_EP. Opt in on Build with synthetic data. Country, risk tier, simulated metrics, goal category and handoffs may reach Ark. Principal is removed. Calls including retries can cost money. An unavailable service pauses the study. Offline mode uses local rules.
- **Private market data** uses `python run.py --market` with IFIND_REFRESH_TOKEN already in the process environment and sufficient rights and quota. This starts in private mode. Refresh on Overview. To keep both services open use GAI_PORT=8766 python run.py --market on a second port. No automatic synthetic replacement. The refresh populates RAM at startup and daily. Raw SQLite archives require separate rights and GAI_LICENSED_CACHE=1. Saving derived private analysis requires explicit licensing and GAI_SAVE_DERIVED=1. Licensed numerical processing stays local. The AI Desk may separately analyze authorized public indicators. Keep exports private. See [setup](docs/data/ifind_setup.md), [tested scope](docs/data/ifind_coverage_report.md) and [license limits](docs/data/data_license_and_limitations.md).
- Run only on your own device. No multi-user isolation. Saved studies contain input amounts in local runtime/runs.sqlite. Keep runtime outside submissions. Never commit credentials or licensed data.

## Architecture and file guide
|Location|Purpose|
|---|---|
|[Company brief and annotated diagrams](docs/company.md)|Product contract, agent team, permissions, workflow, harness and owner gates|
|[Policy](docs/plans/financial_methodology.md), gai/optimizer.py, policy.py, history.py, engine.py|Constraints, return panel analytics, risk and scenarios|
|gai/providers.py, daily.py, increment.py, bookstore.py, pulse.py, registry.py|Vendor, FX and public adapters, in-memory routing and validation. [Data dictionary](docs/data/data_dictionary.md)|
|gai/desk/, skills/desk/, gai/api.py, workflow.py, ark.py, publishing.py|Loopback API, SQLite checkpoints, limited model adapter and evidence-based publication|
|web/src, web/package.json|Builder, navigation, linked charts, history and research workspace|
|skills/SKILL.md, prompts/, AGENTS.md, task.md|Review skill, four role prompts, development policy and resumable status|
|scripts/, tests/, docs/evidence/|Runner utilities, independent tests, synthetic traces and multi-model task packets|

## Verification, recovery and evolution
```sh
python -m pytest -q tests
python -m scripts.proof
python -m scripts.compare11
python -m scripts.impact20
git log --oneline
git fsck --full
```

The proof runs in a temporary database. It interrupts before risk and verifies the original financial result and saved roles after recovery. Restarting the app pauses unfinished runs. Use Saved → Open → Research → Resume within the time budget. Start a new run for a blocked or exhausted study. See [1.1 review, screenshots and evolution](docs/evidence/review11.md) and [1.0 baseline](docs/evidence/REVIEW.md). Optional browser verification requires a running app, Chrome and Playwright available to Node. Run `node scripts/browser.cjs` with NODE_PATH pointing at the external Playwright node_modules directory. This creates a synthetic saved run.

Run DESK_PORT=8765 node scripts/desk20.cjs offline with Playwright, a running offline app, Chrome and runtime/ present. Passing market on port 8776 or demo on 8775 starts a paid study. Check scripts/desk20.cjs before opting in. No paid call is required for pytest.

## Limitations and release
All estimates are illustrative. Private history was 59 months at review, yielding 23 walk-forward months. Reinvestment conventions differ across indices. Ten-year windows are simulated only. The historical simulation uses current weights in sample and omits trading costs and taxes. No eligibility check, order execution, complete currency look-through, point-in-time vintage archive or guarantee. Labels, AI evidence choices and model assumptions require human review. Desktop and emulated narrow screens were tested. Only synthetic data is included for classroom use.

Before formal submission the founder fills in identity, approves any remote and updates the URL if applicable. Rebuild after changes, commit, then run `python -m scripts.package studentID` with the actual student number. The packager checks offline Git history and includes the complete hidden .git directory. No repository creation, publication or deployment is automatic.

### Display update
The current build includes [responsive display fixes and validation](docs/evidence/layout-review.md). Use the loopback URL above. Opening web/dist/index.html directly from disk bypasses the API server.

### Historical 2.0 public beta hosting (no 2.1 deployment)

The public build serves only synthetic prices and public research. Visitors use AI Desk without entering credentials. Use hypothetical inputs only. A random tab-scoped study session gates report access. The hosted Worker relays short-lived jobs through D1 to a dedicated outbound Python host. The host must remain connected and awake. The private development servers are never forwarded. Queued records are deleted on pickup of replies or by periodic cleanup. Local public studies expire after 24 hours and cleanup runs while online. No private iFinD or legacy saved-run endpoints are exposed.

The local launcher is runtime/gateway/Start-GAI.command. Preserve runtime/gateway/key and pool.sqlite across restarts. This release pins a DNS address for the hosted domain with TLS certificate and hostname checks. Refresh the address if the host changes. The SQLite meter reserves each model invocation before submission, including failures and retries. All visitors share 120 attempts, at most one simultaneous study and two starts per tab per hour. New runs need at least nine remaining attempts. This is an invocation limit, not a token or monetary guarantee. The session throttle cannot prevent someone opening new tabs. Monitor the pool with the following command.

    sqlite3 runtime/gateway/pool.sqlite 'select spent,120-spent from pool'

The isolated Sites checkout is runtime/public-gai. Only its deployment files belong in the hosting repository. Rebuild from the project with PYTHONPATH=$PWD .venv/bin/python scripts/public_build.py and keep the existing Sites manifest and migration. Never publish runtime/gateway or copy its credentials into the site.

If the provider account reaches its own usage limit, place an empty file named runtime/gateway/provider.paused on the host. The public host checks it before starts, resumes and calls. Once provider access is restored, rename that file to provider.restored. No restart or quota reset is needed.
