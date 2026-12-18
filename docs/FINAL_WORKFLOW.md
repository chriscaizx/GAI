# Agent Team and Annotated Workflow

## Organization

```mermaid
flowchart TB
  F["Founder / Product Owner<br/>Financial policy, cost, data rights, release"]
  I["Investor<br/>Mandate and exclusions"]
  H["Controller / Harness<br/>State, schema, routing, evidence, budgets"]
  C["Chief Economist<br/>Plan and synthesize"]
  M["Global Macro Researcher"]
  A["Multi-Asset Researcher"]
  S["Portfolio Strategist"]
  R["Investment Risk Analyst"]
  P["Python financial engine<br/>Portfolio construction and hard gates"]
  F --> H
  I --> H
  H --> C
  H --> M
  H --> A
  H --> S
  H --> R
  H --> P
  M -->|macro outlook| A
  A -->|asset views| S
  S -->|proposed class mix| P
  P -->|actual holdings / local checks| R
  R -->|risk factors| C
  P -->|validated facts| C
```

This diagram shows responsibilities and handoffs. The controller mediates each dependency. The existing 3.0 autonomous workflow is sequential, with independent asset batches checkpointed for recovery.

## Execution and recovery

```mermaid
flowchart TD
  U["Customer Request"] --> V{"Validate mandate"}
  V -->|valid| C["Chief Economist Planning"]
  C --> M["Global Macro Research"]
  M -->|dated public evidence| A["Multi-Asset Research"]
  A -->|ratings, confidence, sources| S["Portfolio Strategy"]
  S -->|proposed class weights| P["Portfolio Construction<br/>SLSQP / deterministic constraints"]
  P --> G{"Local financial gates"}
  G -->|fail| X["Blocked: report withheld"]
  G -->|pass| R["Investment Risk Analysis"]
  R -->|AI result| O["Final CIO Synthesis"]
  R -->|bounded failure| B["Labelled local risk factors"]
  B --> O
  O --> D["Customer Delivery"]
  C -.-> Q["Checkpoint / audit after validated steps"]
  M -.-> Q
  A -.-> Q
  S -.-> Q
  P -.-> Q
  R -.-> Q
  O -.-> Q
  Q --> Z["Resume from last completed stage"]
  V -->|invalid| X
```

Model transport, quota, parsing and schema errors are captured as typed failures. The bounded retry mechanism attempts the same configured route as appropriate, and the controller saves progress. In custom API mode no administrator route is substituted. Resume checks snapshot, age, version and budget. Risk analysis has a local disclosure fallback; failed financial hard gates remain blocking. No subjective committee or downstream veto is active in the current workflow.

## Roles, tools, contracts and permissions

| Role | Inputs | Outputs / handoff | Research skills and knowledge |
|---|---|---|---|
| Chief Economist (planning) | Sanitized mandate categories | Research task assignments to macro and asset analysts | Define scope from the customer objective; active Plan schema |
| Global Macro Researcher | Task, authorized public releases | Growth, inflation, policy, scenarios, evidence IDs to asset analyst and strategist | Generates search phrases; controller executes bounded official-source lookup; Macro schema |
| Multi-Asset Researcher | Macro outcome, separate search results | Five-class scoped ratings, confidence, thesis, risks and limits | Two independent asset batches; evidence IDs checked locally; abstention respected |
| Portfolio Strategist | Public macro and asset views, sanitized mandate | Proposed nonnegative class weights summing to one, rationale and scenario assumptions | JSON contract checked before financial engine; financial constraints enforced outside the model |
| Investment Risk Analyst | Public research, actual simulated holdings or authorized public context, local checks | 3–6 risks, impacts, monitors, downside and limitations | Structured risk-analysis schema; rule fallback on technical failure |
| Chief Economist (synthesis) | Public findings, validated simulated actual holdings, risk summary | Coherent summary, risk discussion, monitor and approved source IDs | Client report schema; shares the CIO configuration with planning |

Only the harness can fetch evidence, calculate and save states. Model tasks cannot access the filesystem, broker, financial account or raw private market data. Runtime role instructions are in `gai/desk/autonomous30.py`; JSON output schemas are in `skills/desk/risk-analysis.json` and `client-report.json`. Earlier reusable role playbooks, prompts and skills remain in `skills/` and `prompts/` as development evidence. The autonomous implementation uses its scoped runtime prompts and contracts, not automatic inheritance of the developer's installed skills.

The model provider sends only the role's needed public observations and sanitized mandate categories. Principal and licensed numerical results stay local. The Python engine computes weights, implementation amounts, risk metrics and stress outcomes. The founder retains financial policies, costs, eligibility, data rights and release/acceptance decisions.
