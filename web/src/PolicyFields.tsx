import React from "react";

export function PolicyFields({ p, setP }: { p: any; setP: (patch: any) => void }) {
  const horizons = [1, 3, 5, 10];
  const methods = [
    { id: "strategic", title: "Strategic", desc: "Long-term allocation based on broad market assumptions." },
    { id: "goal", title: "Goal-aware", desc: "Penalise return shortfalls within the same risk limits." }
  ];
  const estimators = [
    { id: "shrink", title: "Shrinkage estimate", desc: "Default 50% median shrinkage; balanced toward stability." },
    { id: "mean", title: "Historical mean", desc: "Annual historical average return assumptions." }
  ];

  return (
    <div className="pf11">
      <fieldset className="pf11-group">
        <legend className="pf11-label">Investment horizon</legend>
        <div className="pf11-segment" role="group" aria-label="Investment horizon">
          {horizons.map((h) => (
            <button
              key={h}
              type="button"
              aria-pressed={p.horizon === h}
              className={"pf11-seg" + (p.horizon === h ? " is-active" : "")}
              onClick={() => setP({ horizon: h })}
            >
              <strong>{h===10?"10+":h}</strong>
              <span>{h === 1 ? "year" : "years"}</span>
            </button>
          ))}
        </div>
        <p className="pf11-hint">Changing horizon updates suitability review only.</p>
      </fieldset>

      <fieldset className="pf11-group">
        <legend className="pf11-label">Allocation method</legend>
        <div className="pf11-cards">
          {methods.map((m) => (
            <button
              key={m.id}
              type="button"
              aria-pressed={p.method === m.id}
              className={"pf11-card" + (p.method === m.id ? " is-active" : "")}
              onClick={() => setP({ method: m.id })}
            >
              <span className="pf11-radio" aria-hidden="true" />
              <strong>{m.title}</strong>
              <small>{m.desc}</small>
            </button>
          ))}
        </div>
      </fieldset>

      <fieldset className="pf11-group">
        <legend className="pf11-label">Return estimator</legend>
        <div className="pf11-cards">
          {estimators.map((e) => (
            <button
              key={e.id}
              type="button"
              aria-pressed={p.estimator === e.id}
              className={"pf11-card" + (p.estimator === e.id ? " is-active" : "")}
              onClick={() => setP({ estimator: e.id })}
            >
              <span className="pf11-radio" aria-hidden="true" />
              <strong>{e.title}</strong>
              <small>{e.desc}</small>
            </button>
          ))}
        </div>
        <p className="pf11-hint">Estimation window: 36 months.</p>
      </fieldset>

      <style>{`
.pf11{display:grid;gap:14px;color:#0b2f44;font:14px/1.35 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
.pf11-group{margin:0;padding:0;border:0;display:grid;gap:8px}
.pf11-label{padding:0;font-weight:700;color:#083344;font-size:13px;letter-spacing:.01em}
.pf11-segment{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}
.pf11-seg,.pf11-card{border:1px solid #b8d7dc;background:#fff;border-radius:12px;color:#0b2f44;cursor:pointer;text-align:left;transition:border-color .15s,box-shadow .15s,background .15s}
.pf11-seg{min-height:58px;padding:8px 4px;display:grid;place-items:center;gap:1px}
.pf11-seg strong{font-size:16px;color:#0f766e}
.pf11-seg span{font-size:10px;color:#52707a;text-align:center}
.pf11-seg:hover,.pf11-card:hover{border-color:#0f766e}
.pf11-seg.is-active,.pf11-card.is-active{border-color:#0f766e;background:#f0fdfa;box-shadow:0 0 0 2px rgba(15,118,110,.16)}
.pf11-cards{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.pf11-card{padding:11px;display:grid;grid-template-columns:18px 1fr;gap:2px 8px;min-height:96px}
.pf11-radio{grid-row:1/3;width:16px;height:16px;margin-top:2px;border:2px solid #8bb6bd;border-radius:50%;box-sizing:border-box;position:relative}
.pf11-card.is-active .pf11-radio{border-color:#0f766e}
.pf11-card.is-active .pf11-radio:after{content:"";position:absolute;inset:3px;border-radius:50%;background:#0f766e}
.pf11-card strong{font-size:13px}
.pf11-card small{grid-column:2;font-size:11px;color:#52707a;line-height:1.35}
.pf11-hint{margin:0;color:#5d7882;font-size:11px}
@media(max-width:360px){.pf11{gap:12px}.pf11-segment{gap:4px}.pf11-seg{min-height:54px;padding:6px 2px}.pf11-seg span{font-size:9px}.pf11-cards{grid-template-columns:1fr;gap:6px}.pf11-card{min-height:auto;padding:10px}.pf11-card small{font-size:10px}}
      `}</style>
    </div>
  );
}
