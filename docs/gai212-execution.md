# GAI 2.1.2 execution packets

## Checkpoint

Base commit `413be33` includes the already verified 2.1.1 committee repair in `c97b02c`. Preserve numeric ratings from −2 to +2, nullable scores for insufficient evidence, and archived result compatibility. Prior verification is documented in [committee-resolution.md](evidence/gai21/committee-resolution.md).

Use Volcengine Ark Kimi 3.1 Pro. The Ark resource query confirmed model `kimi-k3-1-pro-261024` on Beijing endpoint `<redacted-ark-endpoint>` in Running status. A minimal text inference returned `ARK_KIMI_OK` with status completed, 42 tokens and receipt `resp_02179742592952220dcde96c33d687c23806ad41d82ca37a0e9fb`. No project files were sent. This confirms access at probe time. Remaining account quota was not measured. The previous Kimi Code OAuth 429 belongs to a different service and does not block this endpoint. Legacy DeepSeek routes remain in the project and are the first engineering change.

## Packet A for Kimi

Use the repo workspace through a local executor. The verified Ark endpoint returns text. If no workspace-capable runner is configured, return focused patches for Codex to apply and verify locally. Start with the model selection in `gai/desk/model.py`, `gai/desk/controller.py`, `gai/api.py`, `gai/ark.py`, `scripts/dispatch.py` and `scripts/public_host.py`. Identify any remaining launcher and compatibility paths. Disable all active DeepSeek selection and fallback. Keep archived receipts readable. Use explicit, separately authorized runtime credentials. Do not reuse a personal CLI session in a public server or assume that the CLI probe authorizes an API endpoint. Report a clear unavailable state when a required connection is absent. Preserve offline operation. Verify by mocking provider dispatch and proving no DeepSeek request is reachable even with stale variables.

Next, incrementally extend `gai/desk/feeds.py`, `guard.py`, `quality.py`, the research catalog, and `contracts.py`. Build a seven-class evidence coverage registry before introducing tests for direct ratings. Each observation needs an ID, source, indicator, geographic scope, unit, timestamp, status and permission. Keep direct fundamentals and macro transmission signals separate. Reject misplaced, stale or unauthorized sources. Only a supported numeric rating may reach the committee score map. A null rating still carries its rationale and evidence gaps. Show coverage honestly if a class lacks sources. Verify any provider terms before external data use and keep iFinD private.

Then connect the validated proposal to `research.py`, `controller.py`, `finance.py` and `mapping.py`. Keep committee and independent risk verdicts independent, preserve bounded repair, and preserve SAA for unrated slices. A null score cannot fund a tactical shift. A genuine neutral score remains distinguishable. Verify exclusion, weight and risk limits, repair-cap failure and archive replay. Retain meaningful commit boundaries. Update the data dictionary and state after implementation.

## Packet B for Doubao

Start after Codex accepts the backend contract. Work directly from your own development interface without an Ark intermediary. Own `web/src/Matrix.tsx`, `Desk.tsx`, and related presentation files. Show direct ratings, macro transmission signals and unavailable evidence separately. Distinguish score zero from null and surface source scope and dates. Drive status and report contents from the backend. Preserve archived results and financial rules. Provide desktop and mobile captures plus interaction results. File an interface request for any missing API field.

## Acceptance

Each handoff lists changed files and purpose, implementation summary, test commands and results, remaining issues, and the exact review locations. Include a sanitized receipt for each real model call. Kimi runs regular regression checks. Codex reviews key financial and permissions diffs, confirms the contract with Doubao, and independently verifies the final flow. Run one synthetic-portfolio browser study using an authorized real model, and keep verified and blocked records distinct. Git checkpoint before release. Founder retains deployment and spending approval.

## Frontend contract for this checkpoint

Within `result.ratings[]`, consume optional `quality.evidenceCoverage` with shape `{state: "direct" | "macro" | "insufficient", scope: string, direct: string[], macro: string[], rejected: Record<string,string>}`. It describes the sources cited by that view. It does not express confidence or committee approval. Show the class and decision separately. Null score means not rated, even when a macro transmission signal is present. Numeric zero depicts an approved Neutral only when the run is verified. Missing coverage metadata on an archived study stays visually distinct from a fresh study with insufficient evidence. Do not expose any raw provider diagnostics or model trace. Attach screenshots at desktop and mobile widths using synthetic data.

## Follow-up to the missing ratings

The stricter direct-evidence gate in 2.1.2 extended the protection added after 2.1.1 committee failures. Most approved observations characterize macro transmission, and the only broad direct match available at that point was a US cash reference. The committee was correct to withhold a cash fund view based on a bill yield alone. Collection success and coverage for a particular rating are separate checks.

The 2.1.3 local review adds a market trend rating calculated after verification, using only licensed, validated iFinD observations already present in the matching market snapshot. Eligible proxies are equal weighted within each class each month. The two windows compound three and six completed monthly returns in the investor base currency. Both must exceed +0.5% for Positive or fall below −0.5% for Negative. Other combinations are Mixed or flat. This threshold is a display convention, not a calibrated forecast. Cash, stale panels and synthetic or incomplete series do not receive the signal. Price basis is shown. The local result stays in the in-memory private study. Neither the source prices nor the resulting trend rating enter prompts, committee scores or tactical weights.
