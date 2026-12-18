# Global Allocation AI (GAI)

**Student:** 蔡兆鑫 · **Student ID:** 27EMF001
**Course:** AI Coding in Finance, Fall 2026 · Fudan University
**Company:** Global Allocation AI · AI-native investment research prototype
**GitHub:** [https://github.com/chriscaizx/GAI](https://github.com/chriscaizx/GAI) · Public course repository; the submission also includes complete offline Git history.

## Company and product

GAI serves self-directed secondary-market investors based in China (CNY) and the United States (USD). It coordinates five AI research roles to turn an investment mandate into current-market research views, an illustrative multi-asset allocation constrained by deterministic calculations, and a report with investment rationale, risk factors and sources. The founder retains investment policy, spending, data rights, public release and acceptance decisions. GAI is an educational research prototype without order execution or guaranteed returns.

The available allocation classes are global equity, government bonds, gold, commodities and cash. Users may set their capital, target return, risk preference, time horizon, asset exclusions and liquidity preferences. The homepage displays daily iFinD ETF observations when locally authorized, or available official public FX and rate observations. Portfolio data is tracked separately. Historical demos use real archived research calls and explicitly synthetic risk data.

Read the [company brief](docs/company.md), [annotated team and workflow](docs/FINAL_WORKFLOW.md), [financial methodology](docs/FINAL_METHODOLOGY.md), [teacher guide](docs/TEACHER_GUIDE.md) and [verification and evolution note](docs/FINAL_VERIFICATION.md).

## Setup and run

Tested with Python 3.13, Node.js and npm. From the extracted project directory `ACF`:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm --prefix web ci
npm --prefix web run build
GAI_PORT=8817 python run.py
```


The ZIP includes compiled frontend assets, so npm setup/build can be skipped when running the included UI. Open **http://127.0.0.1:8817/**. No separate web server, external database, iFinD subscription or AI login is required to open the site and its demonstrations.

Dependencies are pinned in `requirements.txt` (FastAPI, Uvicorn, pandas, NumPy, SciPy, scikit-learn, Requests, Pydantic and test tools); the React/TypeScript frontend uses the package lock in `web/`.

## Teacher API configuration

1. Open **AI Model Settings** on the homepage. Select OpenAI or OpenAI-compatible.
2. Enter your HTTPS API base URL, API key and enabled model ID. OpenAI uses `https://api.openai.com/v1`. Other providers must offer compatible Chat Completions.
3. Click **Test Connection** for a small real JSON request; select an assigned role if desired. **Save / Apply Settings** installs the configuration for the current local backend process without an API request.
4. By default all five roles use the same model. Expand **Advanced Model Assignment** to override role settings. Chief Economist planning and final synthesis share the same assignment. A different API URL requires a separate key.
5. Start an allocation. A saved custom API is used exclusively, including for retries and resumed custom studies. **Clear Settings** removes the session configuration and makes fresh AI research offline. After a restart, re-enter your own settings to resume.
6. Without an API, open **China demo** or **US demo**. Each is an archived, anonymized research case with a dated real model-call record and synthetic portfolio history.

An editable request-shape sample is in config/model-settings.example.json; do not fill or commit real keys in that file. Use the UI.

The local provider uses HTTPS public DNS destinations, rechecks and pins the resolved address, verifies TLS, blocks private IPs and redirects, and keeps keys in server memory. It supports OpenAI's Chat Completions JSON Schema and prompt-based JSON for compatible services, both with local schema/business validation. Provider compatibility varies, and the generic API integration was tested with controlled HTTP responses; no real teacher API key was available for final testing. See [OpenAI API reference](https://developers.openai.com/api/reference/resources/chat) and [structured output guide](https://developers.openai.com/api/docs/guides/structured-outputs).

For the developer's local setup only, `GAI_RESEARCH_PROVIDER=codex GAI_PORT=8817 python run.py` selects an installed, authenticated Codex CLI. Ark may be selected by existing authorized endpoint settings. These optional routes are never required for the teacher's BYOK configuration. Private iFinD access is opt-in and uses `IFIND_REFRESH_TOKEN` from the local environment: run `python run.py --market` only if authorized to use market data for portfolio research. Without `--market`, research uses the labelled synthetic risk panel even if current homepage data is available.

## Agent team and workflow

Customer mandate → Chief Economist planning → Global Macro Research → Multi-Asset Research → Portfolio Strategy → local Portfolio Construction → Investment Risk Analysis → final Chief Economist synthesis → customer result.

The controller runs structured, bounded research calls, executes permitted public-source lookups, keeps checkpoints and audit events, validates evidence IDs and numeric constraints, and resumes from completed stages. Portfolio construction is local Python. Risk analysis produces disclosures rather than an approval verdict; if the model is unavailable, rule-generated risk factors are explicitly labelled. Final report generation requires a valid computed portfolio.

## File guide

| Location | Purpose |
|---|---|
| `run.py`, `gai/api.py` | Local service, data and UI API |
| `gai/desk/controller.py`, `autonomous30.py`, `research.py`, `store.py` | Orchestration, checkpoints, role instructions and receipts |
| `gai/desk/byok.py`, `settings_routes.py`, `model.py`, `codex_model.py` | Custom API, settings, model adapters and retries |
| `gai/desk/public_search30.py`, `gai/home_market.py`, `gai/providers.py` | Public research tools and independent homepage market feed |
| `gai/desk/finance.py`, `investment_risk.py`, `gai/optimizer.py`, `gai/policy.py` | Local allocation, risk and financial checks |
| `skills/`, `prompts/` | Current JSON contracts and historical role playbooks; active autonomous instructions are in `autonomous30.py` |
| `web/src/`, `web/src/demo/`, `web/dist/` | UI, sanitized archived cases and built assets |
| `tests/`, `docs/evidence/` | Numerical, contract, workflow and recovery evidence |
| `docs/`, `task.md`, `AGENTS.md` | Project requirements, architecture and development history |
| `scripts/package.py` | Offline submission packaging helper |

## Verification and examples

```sh
python -m pytest -q
```

Historical model receipts and examples are under `docs/evidence/gai30/`, `gai301/` and `gai303/`. The two UI archives show complete China/US studies and five-class ratings, including explicit Not Rated states. The final validation scope and limitations are listed in [FINAL_VERIFICATION.md](docs/FINAL_VERIFICATION.md). Tests use controlled synthetic/mock responses where indicated.

## Limitations

The public research tool indexes selected official publisher releases and authorized observations, with limited breadth and varying freshness. The data layer does not claim unrestricted global real-time coverage. Public research is distinct from the synthetic portfolio history in demo mode. Historical expected returns, volatility and illustrative stress shocks are not a forward return guarantee. Market accessibility, currency exposure, actual transaction costs and financial suitability are not fully verified. Public redistribution and external processing of licensed iFinD data are restricted. The local application is designed for one operator and has no production authentication or public hosting.
