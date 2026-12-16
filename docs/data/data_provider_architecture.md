> **Version 2.0** · See [active research workflow, permissions and financial rules](../research20.md) and [verified scope](../evidence/review20.md). The material below documents the retained baseline.

# Python Portfolio Provider — Technical Handbook

## Interface
- `IFind.history(codes, start, end, adjust, monthly) -> DataFrame`
  - `codes`: instrument identifiers.
  - `start`/`end`: date bounds.
  - `adjust`: price adjustment convention.
  - `monthly`: resampling flag.
- `IFind.convert(df, native, base)`: converts `native` currency to `base` using ECB unit-per-EUR rates; uses latest prior rate within ≤5 days.
- `IFind.edb(ids, start, end)`: returns raw economic tables.
- `IFind.latest(codes) -> DataFrame`: latest observations.
- Process-local cache for history, EDB tables and FX. Latest observations should be treated as uncached.

## Sources
- **Synthetic**: generated series for testing, schema validation, and pipeline dry runs. Never treat as market evidence.
- **Licensed import**: vendor data ingested under license terms; retain provenance and redistribution constraints.

## Review checklist (includes manual controls)
1. **Schema check**: verify index type, column names, dtype consistency.
2. **Coverage**: compare requested vs returned date range; flag gaps and stale tails.
3. **Duplicates**: detect repeated timestamps per code.
4. **Missing values**: distinguish non-trading days from data gaps.
5. **Outliers**: screen returns for implausible jumps; review manually when EDB is unavailable.
6. **Adjustment audit**: record `adjust` and `monthly` settings with every extract.
7. **FX audit**: for `convert`, log rate date used; flag if rate older than 5 days.
8. **Provenance**: tag synthetic vs licensed rows; never blend silently.
9. **Cache hygiene**: version cache keys by parameters (`codes`, `start`, `end`, `adjust`, `monthly`).

## Distinguishing Yields, Prices, Total Returns
- **Yields**: quoted as rates (%), not investable levels; do not compound as prices.
- **Prices**: exclude coupons/dividends; suitable for price-return analysis only.
- **Total returns**: include reinvested income; required for performance and risk.
- Check units and naming conventions before aggregation; confirm whether `adjust` encodes split/dividend treatment.
- When mixing instruments, align on return type; comparing a yield series to a price series is invalid.

## Trading Currency vs Economic Currency
Treating trading currency as economic exposure is a common error:
- An instrument traded in USD may derive revenue in EUR, JPY, or EM currencies.
- FX conversion via `convert` adjusts reporting currency, not economic exposure.
- Hedged share classes, local-currency debt, and commodity pricing may diverge from trading currency.
- Document both **trading currency** and **economic currency**; use World Bank CPI as dated background when EDB is unavailable.

## Operational Notes
- Cache improves latency but can mask upstream revisions; refresh deliberately.
- Record non-sensitive provenance only. The snapshot retains observation dates and source tags. Exact FX fixing dates require a separate authorized audit.

## 1.1 daily flow
run.py removes the credential from inherited environment and passes it only to the local private refresher. Startup, UTC date change checked every 15 minutes, or JSON POST /api/refresh share one writer. One-minute cooldown, six refresh attempts per process per UTC day, scheduled retries up to three attempts. Restart resets counters. Fetch funds and domestic series separately, FX by currency. Start ten days before the oldest column tail per batch when available. Public macro series are fetched separately and can be revised. Overlap rebasing uses per-column medians and rejects inconsistent scales. Upstream revisions beyond overlap may require authorized cold reload.

Each month takes the last available observation within five days, without future observations. Failed core refresh retains prior state with a warning. Optional sources can be missing or retained with earlier dates. Licensed SQLite archives store versioned daily books transactionally with digest validation. Daily.restore(country, updated) recreates a case under the same code. Saved study output is frozen independently. Without storage permission only in-memory market data survives during the process. The fixture is deterministic, synthetic and separate.
