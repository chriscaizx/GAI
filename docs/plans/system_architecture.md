> **Version 2.0** · See [active research workflow, permissions and financial rules](../research20.md) and [verified scope](../evidence/review20.md). The material below documents the retained baseline.

# Local research architecture
React + Vite → FastAPI → shared snapshot and constrained analytics → SQLite checkpoints. One local operator. iFinD primary, documented public alternatives where needed, synthetic fixture for reproducible offline operation. Never mix simulated and verified results silently. Track source, units, currency, return basis, cutoff, availability and unknown overlap. No raw query endpoint.

## 1.1
The API selects Daily.case by mode and reporting base. An immutable published case supplies both periods and monthly research. Daily.refresh builds off to the side and publishes after validation. GET /api/config carries version hashes. React sequence guards discard old previews, preserve saved z and flag a changed snapshot. Run submission checks the requested X-Snapshot. The 1.0 snapshot factory remains for replay. See [source contracts](../data/data_provider_architecture.md).

## 2.1 superseding changes

[Investor state machine and research contracts](../research21.md). Public overview flows through the backend cache or the worker relay to the public host. Neither requires a rebuild to refresh. Local private and synthetic panels remain separate. Baseline is a result comparison.
