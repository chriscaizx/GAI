# 2.1.1 committee unblock · 16 December 2026

## Failure evidence retained

Both blocked records are preserved unchanged under [committee21](committee21/):

- [a9319a6f](committee21/blocked-a9319a6f-2.1.json) (methodology 2.1): committee requested revision three times because non-US equity/credit/REIT rows relied on FRED US proxies, then closed BLOCKED.
- [af6b81f](committee21/blocked-af6b81f-2.1.1.json) (partial 2.1.1 fixes): assets had to return an integer score for all seven classes, so it returned Neutral 0 for Equity, Government, Credit, REITs and Cash without class-level evidence. Committee requested class-level evidence three times and closed BLOCKED. The score contract had no legal way to say "not rated".

## Change

- `gai/desk/contracts.py`: `Rating` is now an integer −2..+2 or `null`. `null` is an explicit not-rated state (insufficient evidence), distinct from evidenced Neutral 0. Both `View.score` and `Committee.scores` use it.
- `gai/desk/quality.py`: `check_ratings` rejects a Neutral 0 score unless assessed confidence is Medium (multiple fresh relevant families, direct coverage, no contrary evidence, verified sources). Weak or missing evidence must be `null`.
- `gai/desk/research.py`: assets runs the rating check after quality assessment; prompts describe `null`; committee PASS must reproduce proposed scores including nulls.
- `gai/desk/coverage_policy.py`: regional equity IDs without direct fundamentals are withheld from scoring; approved FX codes are context only; the shared review policy requires evidence for numeric ratings, accepts a disclosed null instead of demanding unavailable data, forbids auto-PASS and keeps reviewer status with the reviewer.
- `gai/desk/roles.py`: asset and committee guides and the common schema note explain not rated versus Neutral.
- `gai/desk/mapping.py`: `balanced` treats `None` as not rated, so it neither trades nor receives funding as a neutral offset.
- `gai/desk/finance.py`: `construct` skips null committee scores; affected rows carry the impact label "Not rated · no active view".
- `gai/desk/controller.py`: methodology 2.1.1; delivers `withheldRegions`; verifies committee score keys match coverage keys.
- `web/src/Matrix.tsx`: null score renders "Not rated · insufficient evidence" in grey with no active bar. `web/src/Desk.tsx`: committee-BLOCKED notice and withheld-region note (from the earlier partial work).
- `pytest.ini`: limits collection to `tests` so archived directories with duplicate test modules do not break collection.

## Verification

- Python suite: 97 passed ([output](tests-committee.txt)), including new tests for explicit not-rated, evidenced Neutral, not-rated exclusion from tilt/funding, committee PASS with nulls, exhausted revision cap, and authorized FX context only.
- Frontend: `npm run build` (tsc --noEmit && vite build) passed; only the pre-existing large-chunk warning.
- Fresh synthetic study [3eea09ec](committee21/verified-3eea09ec-summary.json) via API on an isolated local server (port 8797, methodology 2.1.1, CN / Conservative / 5y / target 4% / classes Equity, Government, Credit, Gold, REITs, Cash / exclude CN and US / demo synthetic panel). Same mandate as af6b81f.
  - Flow: plan → lookup (13 FRED series) → macro → assets → **committee PASS on the first attempt** with all seven scores `null` → strategist → portfolio → risk REVISE (directional narratives for null-rated classes; excluded-region eligibility wording) → assets/macro repair → committee PASS → strategist → portfolio → risk PASS → report. Final status VERIFIED, 17 received model calls.
  - Result: 7 ratings with score `null`, Low confidence; withheldRegions GB/EU/JP/DM/EM; no active rows (zero active tilt); local portfolio checks all true.
- Three earlier attempts in gitignored `runtime/verify21c` were environment setup errors (wrong endpoint inherited from an unrelated process; port collision with an old test server), not product outcomes. They were not added to evidence.

## Remaining limits and trade-offs

- With the current FRED-only catalog, a cautious run can legitimately mark all seven classes not rated; the allocation is then strategic-only with no active tilt. Evidenced Neutral or evidence-backed PASS requires direct class evidence (possible for Government, Cash, Commodities in the unit test, not for Equity/Credit/REITs).
- Model behavior is probabilistic. A committee that still refuses after three revision rounds remains bounded and closes BLOCKED; one verified run does not establish a general completion rate.
- The already running local servers on ports 8793 and 8794 were not restarted and still hold the pre-change code in memory; restart them to pick up 2.1.1. No deployment, push, credential change or private data export was performed.