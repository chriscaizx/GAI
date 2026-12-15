import { useCallback, useEffect, useRef, useState } from "react";

type Run = { id: string; status: string; [k: string]: any };

const STORAGE_KEY = "desk.lastRunId";

export function useDesk() {
  const [run, setRun] = useState<Run | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const seq = useRef(0);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const clearTimer = () => {
    if (timer.current) { clearTimeout(timer.current); timer.current = null; }
  };

  const apply = useCallback((r: Run) => {
    setRun(r);
    sessionStorage.setItem(STORAGE_KEY, r.id);
  }, []);

  const schedule = useCallback((r: Run) => {
    clearTimer();
    if (r.status !== "RUNNING") return;
    timer.current = setTimeout(async () => {
      const my = ++seq.current;
      try {
        const res = await fetch(`/api/research/runs/${r.id}`);
        if (!res.ok) throw new Error(String((await res.json()).detail || res.statusText));
        const data: Run = await res.json();
        if (seq.current !== my) return;
        apply(data);
        schedule(data);
      } catch (e: any) {
        if (seq.current === my) setError(String(e?.message ?? e));
      }
    }, 1500);
  }, [apply]);

  const send = useCallback(async (action: string, body?: any) => {
    clearTimer(); const my = ++seq.current;
    setBusy(true);
    setError(null);
    try {
      let res: Response;
      if (action === "start") {
        res = await fetch("/api/research/runs", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body ?? {}),
        });
      } else {
        if (!run) throw new Error("no active run");
        res = await fetch(`/api/research/runs/${run.id}/${action}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: "{}",
        });
      }
      if (!res.ok) throw new Error(String((await res.json()).detail || res.statusText));
      const data: Run = await res.json();
      if (seq.current !== my) return;
      apply(data);
      schedule(data);
    } catch (e: any) {
      if (seq.current === my) setError(String(e?.message ?? e));
    } finally {
      if (seq.current === my) setBusy(false);
    }
  }, [run, apply, schedule]);

  const open = useCallback(async (id: string) => {
    clearTimer(); const my = ++seq.current;
    setError(null);
    setBusy(true);
    try {
      const res = await fetch(`/api/research/runs/${id}`);
      if (!res.ok) throw new Error(String((await res.json()).detail || res.statusText));
      const data: Run = await res.json();
      if (seq.current !== my) return;
      apply(data);
      schedule(data);
    } catch (e: any) {
      if (seq.current === my) setError(String(e?.message ?? e));
    } finally {
      if (seq.current === my) setBusy(false);
    }
  }, [apply, schedule]);

  useEffect(() => {
    const id = sessionStorage.getItem(STORAGE_KEY);
    if (id) open(id);
    return () => { clearTimer(); seq.current++; };
  }, [open]);

  return { run, error, busy, send, open };
}
