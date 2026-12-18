export function Timeline({ run }: { run: any }) {
  const stages = [
    ["plan", "Chief economist planning"],
    ["lookup", "Evidence lookup"],
    ["macro", "Global macro"],
    ["assets", "Multi-asset research"],
    ["committee", "Research review & committee"],
    ["strategist", "Portfolio strategy"],
    ["portfolio", "Portfolio construction"],
    ["risk", run.methodology === "3.0-autonomous" ? "Investment Risk Analysis" : "Independent risk review"],
    ["report", "Final CIO synthesis"],
  ] as const;
  const flow = run.methodology === "3.0-autonomous" ? stages.filter(([id]) => id !== "lookup" && id !== "committee") : stages;

  const statusName: Record<string, string> = {
    RUNNING: "Running",
    VERIFIED: "Verified",
    PAUSED: "Paused",
    BLOCKED: "Blocked",
    CANCELLED: "Cancelled",
    FAILED: "Failed",
  };

  const statusColor: Record<string, string> = {
    RUNNING: "#7ef0c4",
    VERIFIED: "#58d6a3",
    PAUSED: "#ffd166",
    BLOCKED: "#ff8f70",
    CANCELLED: "#9aa7bd",
    FAILED: "#ff6b6b",
  };

  const completed = new Set<string>(Array.isArray(run?.completed) ? run.completed : []);
  const events = Array.isArray(run?.events) ? run.events : [];
  const currentIndex = Math.max(0, flow.findIndex(([id]) => id === run?.stage));
  const c = statusColor[run?.status] || "#9aa7bd";

  const fmt = (t: string) => {
    const d = new Date(t);
    if (Number.isNaN(d.getTime())) return t;
    return d.toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
  };

  return (
    <section
      className="rail20"
      style={{
        width: "min(100%, 275px)",
        boxSizing: "border-box",
        overflow: "hidden",
        borderRadius: 18,
        padding: 14,
        color: "#eaf7ff",
        background:
          "linear-gradient(160deg, #061526 0%, #0a1f35 58%, #092438 100%)",
        border: "1px solid rgba(126,240,196,.22)",
        boxShadow: "0 14px 34px rgba(0,0,0,.28)",
        fontFamily:
          "Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, sans-serif",
      }}
    >
      <style>{`
        .rail20 *{box-sizing:border-box}
        .rail20 .head20{display:flex;gap:9px;align-items:flex-start;justify-content:space-between}
        .rail20 .kicker20{font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:#8ee7c6;font-weight:800}
        .rail20 h3{margin:3px 0 0;font-size:16px;line-height:1.15;color:#f4fbff}
        .rail20 .pill20{display:inline-flex;align-items:center;gap:5px;flex:0 0 auto;border:1px solid rgba(255,255,255,.12);border-radius:999px;padding:4px 7px;font-size:10px;font-weight:750;color:#dff8ef;background:rgba(255,255,255,.06)}
        .rail20 .dot20{width:6px;height:6px;border-radius:50%;background:var(--c);box-shadow:0 0 10px var(--c)}
        .rail20 .meta20{margin-top:8px;font-size:11px;color:#aebed0;overflow-wrap:anywhere}
        .rail20 .steps20{position:relative;margin-top:13px;padding:2px 0 2px 2px;display:grid;gap:7px}
        .rail20 .step20{position:relative;display:grid;grid-template-columns:18px minmax(0,1fr);gap:7px;align-items:center;min-width:0}
        .rail20 .line20{position:absolute;left:7px;top:13px;bottom:-9px;width:1px;background:rgba(169,188,210,.24)}
        .rail20 .step20:last-child .line20{display:none}
        .rail20 .mark20{width:15px;height:15px;border-radius:50%;display:grid;place-items:center;background:#102b42;border:1px solid rgba(255,255,255,.16);z-index:1}
        .rail20 .mark20 span{width:6px;height:6px;border-radius:50%;background:#607186}
        .rail20 .done20 .mark20{border-color:#7ef0c4;background:rgba(126,240,196,.16)}
        .rail20 .done20 .mark20 span{background:#7ef0c4;box-shadow:0 0 8px rgba(126,240,196,.8)}
        .rail20 .active20 .mark20{border-color:var(--c);box-shadow:0 0 0 3px rgba(126,240,196,.10)}
        .rail20 .active20 .mark20 span{background:var(--c);box-shadow:0 0 10px var(--c)}
        .rail20 .label20{font-size:11px;font-weight:730;color:#c9d7e4;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
        .rail20 .done20 .label20,.rail20 .active20 .label20{color:#f2fbff}
        .rail20 .events20{margin-top:13px;border-top:1px solid rgba(255,255,255,.10);padding-top:10px;display:grid;gap:8px;max-height:178px;overflow:auto;scrollbar-width:thin}
        .rail20 .event20{min-width:0;border-radius:11px;padding:8px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.07)}
        .rail20 .time20{font-size:9px;color:#8ee7c6;font-weight:750;letter-spacing:.03em}
        .rail20 .msg20{margin-top:3px;font-size:11px;line-height:1.35;color:#d9e5ef;overflow-wrap:anywhere}
        .rail20 .stage20{margin-top:4px;font-size:9px;color:#91a3b7;text-transform:uppercase;letter-spacing:.10em;font-weight:800}
        @media (max-width:320px){.rail20{padding:11px;border-radius:15px}.rail20 h3{font-size:15px}}
      `}</style>

      <div className="head20">
        <div style={{ minWidth: 0 }}>
          <div className="kicker20">AI Research Team</div>
          <h3>Activity Status</h3>
        </div>
        <div className="pill20" style={{ ["--c" as any]: c }}>
          <span className="dot20" />
          {statusName[run?.status] || run?.status || "Unknown"}
        </div>
      </div>

      <div className="meta20">
        Run {String(run?.id || "—")} · Stage:{" "}
        {stages.find(([id]) => id === run?.stage)?.[1] || "Not started"}
      </div>

      <div className="steps20" style={{ ["--c" as any]: c }}>
        {flow.map(([id, name], i) => {
          const isActive = id === run?.stage;
          const isInterrupted = isActive && ["PAUSED", "BLOCKED", "FAILED", "CANCELLED"].includes(run.status);
          const isDone = completed.has(id) && !isInterrupted && (
            id !== "report" || (run?.status === "VERIFIED" && completed.has("risk"))
          );
          const state = isDone ? "Completed" : isActive ? (statusName[run.status] || "Running") : "Pending";
          return (
            <div
              key={id}
              className={`step20 ${isDone ? "done20" : ""} ${isActive ? "active20" : ""}`}
              title={`${name} · ${state}`}
            >
              <span className="line20" />
              <span className="mark20"><span /></span>
              <span className="label20">
                {i + 1}. {name} · {state}
              </span>
            </div>
          );
        })}
      </div>

      <div className="events20" aria-label="Event activity">
        {events.length === 0 ? (
          <div className="event20">
            <div className="msg20">No event activity recorded yet.</div>
          </div>
        ) : (
          events.slice().reverse().map((e: any, i: number) => (
            <div className="event20" key={`${e?.time || ""}-${i}`}>
              <div className="time20">{fmt(e?.time || "")}</div>
              <div className="msg20">{e?.message || "No message"}</div>
              <div className="stage20">
                {stages.find(([id]) => id === e?.stage)?.[1] || e?.stage || "General"}
              </div>
            </div>
          ))
        )}
      </div>
    </section>
  );
}
