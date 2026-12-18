# Verification, Updates and Recovery

## Course rubric crosswalk

The Fall 2026 FinalProject.pdf asks for an individual financial service prototype, a named AI-native company with defined customer and quality criteria, annotated team/workflow and role specifications, documented code/skills/prompts/setup/inputs/outputs, evidence of verification, updates and recovery, meaningful commits and one offline ZIP with complete hidden Git history. The following files cover each requirement.

| Requirement | Evidence |
|---|---|
| Company, customer need, value, scope, quality and owner responsibilities | README.md and company.md |
| Annotated organization/workflow, roles, inputs/outputs, tools, skills, rights and handoffs | FINAL_WORKFLOW.md and runtime role/contract files |
| Deterministic financial methodology and product outputs | FINAL_METHODOLOGY.md, archived CN/US examples in web/src/demo/ |
| Setup and independent operation | README.md and TEACHER_GUIDE.md |
| Verification and recovery | tests/, evidence/ and task.md |
| Git development history | Local repository and independently extractable submission (full branch ancestry; authorized endpoint identifiers redacted only in the delivery copy) |

## Development and evolution

- **Baseline and 1.1:** fixed deterministic allocation, validated data and baseline analytics. Earlier plans, commits and evidence show the progression through tested market providers and risk calculations.
- **2.0 to 2.2:** independent research roles and committee review. Evidence insufficiency could cause a missing rating or blocked review; the project retained explicit Not Rated and scoped approvals. See evidence/gai21/ and evidence/gai22/.
- **3.0:** the chosen product architecture moved to autonomous source requests and scoped asset views with a deterministically constrained strategist proposal. See evidence/gai30/cn-run.json and us-run.json for real calls using simulated portfolio history.
- **3.0.1:** a real Coze risk timeout near 90 seconds motivated per-stage timeouts, typed failures, alternate routes and checkpoint recovery. See evidence/gai301/recovery.json.
- **3.0.2:** a third-party review patch added validated asset batches, structured-output handling and retry adjustments. Initial Coze resume exposed a real usage cap; the local Codex runtime subsequently ran the research stages. No claim is made of new free quota.
- **3.0.3:** independent subjective approval was replaced by Investment Risk Analysis while preserving quantitative gates. The earlier Chinese study continued from its validated portfolio. Real Codex risk output supplied six factors; after a CIO schema failure the report resumed and became VERIFIED. Original plan, macro, assets, strategy and portfolio hashes stayed unchanged. See evidence/gai303/recovery.json.
- **Homepage refinement:** separated daily iFinD data from the stable research fixtures. On the previous local acceptance run, all thirteen ETF proxy rows had observations dated 2026-12-17 and valid 1W/1M/6M/1Y return calculations. Cash-rate reference from official US Treasury. Failure retains last valid data or displays unavailable.

## Final delivery verification

The two course examples come from completed local China and United States research records dated 2026-12-17 and 2026-12-18. Only the public-research report, hypothetical principal, synthetic portfolio facts and sanitized call/tool summaries are included. No private market history, token or full runtime store is packaged. Each example has five research views, a constructed portfolio with all local checks passing, and six AI risk factors. A null rating remains null.

The custom API adapter uses OpenAI Chat Completions or compatible HTTPS endpoints. The controlled regression suite checks default inheritance, independent role assignment, actual stage handoffs using mocked HTTP, private-address rejection, credential isolation, explicit test/save/clear, blocked credential-less resume and financial gates. It exercises a complete synthetic test run using the custom provider. No authorized OpenAI API key is configured in the development environment; real BYOK network inference is unverified and is not represented as completed. The historical model runs above are real Codex/Ark calls, separate from this test.

Final test and artifact validation records are listed in evidence/final-delivery.md. The public course repository is [https://github.com/chriscaizx/GAI](https://github.com/chriscaizx/GAI). The original development history is retained locally; the public repository uses the approved sanitized submission lineage. The packaged copy redacts historic personal Ark endpoint identifiers with explicit founder approval, retaining every development commit and its message. Original history is unchanged. All current source, builds and evidence are checked for credentials before the archive is generated.
