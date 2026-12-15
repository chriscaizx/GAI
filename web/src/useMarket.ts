import { useCallback, useEffect, useRef, useState } from "react";

export interface MarketMeta {
  hash?: string;
  [key: string]: unknown;
}

export interface MarketPeriod {
  [key: string]: unknown;
}

export interface MarketMacro {
  [key: string]: unknown;
}

export interface Market {
  meta?: MarketMeta;
  periods: Record<string,MarketPeriod[]>;
  macro: string[];
}

export interface UseMarketResult {
  market: Market | null;
  marketError: string | null;
  refresh: () => Promise<void>;
  busy: boolean;
  version: string | undefined;
}

export function useMarket(
  country: string,
  mode: string,
  refreshKey: number
): UseMarketResult {
  const [market, setMarket] = useState<Market | null>(null);
  const [marketError, setMarketError] = useState<string | null>(null);
  const [busy, setBusy] = useState<boolean>(false);

  // Tracks the currently active GET (initial load or post-refresh fetch).
  const fetchAbortRef = useRef<AbortController | null>(null);
  // Tracks the currently active POST /api/refresh request.
  const refreshAbortRef = useRef<AbortController | null>(null);
  // Monotonic token to guard against stale async completions.
  const seqRef = useRef<number>(0);
  // Coalesce overlapping refresh() calls.
  const refreshInFlightRef = useRef<boolean>(false);
  // Latest country/mode to avoid refreshing for stale params.
  const paramsRef = useRef<{ country: string; mode: string }>({ country, mode });
  paramsRef.current = { country, mode };

  const fetchLatest = useCallback(
    async (c: string, m: string, token: number): Promise<void> => {
      fetchAbortRef.current?.abort();
      const controller = new AbortController();
      fetchAbortRef.current = controller;

      try {
        const url = `/api/market?country=${encodeURIComponent(
          c
        )}&mode=${encodeURIComponent(m)}`;
        const res = await fetch(url, { signal: controller.signal });
        if (token !== seqRef.current) return;
        if (!res.ok) {
          throw new Error((await res.json()).detail || "Market unavailable");
        }
        const data = (await res.json()) as Market;
        if (token !== seqRef.current) return;
        setMarket(data);
        setMarketError(null);
      } catch (err) {
        if (controller.signal.aborted) return;
        if (token !== seqRef.current) return;
        const message = err instanceof Error ? err.message : "Unknown error";
        setMarketError(message);
      }
    },
    []
  );

  useEffect(() => {
    const token = ++seqRef.current;
    // Invalidate any in-flight manual refresh tied to old params.
    refreshAbortRef.current?.abort();
    refreshAbortRef.current = null;
    refreshInFlightRef.current = false;

    setMarket(null);setMarketError(null);setBusy(false)
    fetchLatest(country, mode, token);

    return () => {
      fetchAbortRef.current?.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [country, mode, refreshKey]);

  const refresh = useCallback(async (): Promise<void> => {
    if (refreshInFlightRef.current) return;
    refreshInFlightRef.current = true;
    setBusy(true);

    const token = ++seqRef.current;
    const controller = new AbortController();
    refreshAbortRef.current = controller;
    const { country: c, mode: m } = paramsRef.current;

    try {
      const res = await fetch("/api/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
        signal: controller.signal,
      });
      if (token !== seqRef.current) return;
      if (!res.ok) {
        throw new Error((await res.json()).detail || "Refresh failed");
      }

      // Fetch latest after successful refresh. Preserve old market values,
      // do NOT clear marketError here — only a successful GET clears it.
      await fetchLatest(c, m, token);
    } catch (err) {
      if (controller.signal.aborted) return;
      if (token !== seqRef.current) return;
      const message =
        err instanceof Error ? err.message : "Refresh failed";
      // Preserve old market values on failed refresh; surface the error.
      setMarketError(message);
    } finally {
      if (refreshAbortRef.current === controller) {
        refreshAbortRef.current = null;
        refreshInFlightRef.current = false;
      }
      // Only drop busy if we're still the latest sequence, to avoid
      // a stale refresh toggling busy off under a newer operation.
      if (token === seqRef.current) {
        setBusy(false);
      }
    }
  }, [fetchLatest]);

  const version = market?.meta?.hash;

  return { market, marketError, refresh, busy, version };
}
