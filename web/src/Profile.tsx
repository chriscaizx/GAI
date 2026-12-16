import React, { useState } from "react";

export function Profile({ p, setP, submit, offline, busy, error, registry }: any) {
  const [advanced, setAdvanced] = useState(false);
  const [touched, setTouched] = useState(false);
  const countries = ["US", "CN", "GB"];
  const risks = ["Conservative", "Moderate", "Aggressive"];
  const classes = ["Equity", "Government", "Credit", "Gold", "Commodities", "REITs", "Cash"];
  const regions = ["US", "CN", "GB", "EU", "JP", "DM", "EM"];
  const currencies: any = { US: "USD", CN: "CNY", GB: "GBP" };
  const capital = Number(p.capital);
  const target = Number(p.target);
  const loss = p.loss === null || p.loss === "" ? null : Number(p.loss);
  const valid = p.country in currencies && Math.abs(capital*100-Math.round(capital*100))<1e-6 && p.target!=="" && capital > 0 && capital <= 1e10 &&
    Number.isFinite(target) && target >= 0 && target <= 1 && [1, 3, 5, 10].includes(Number(p.horizon)) &&
    risks.includes(p.risk) && Array.isArray(p.classes) && p.classes.length &&
    (!Math.max(p.reserve,p.liquidity)||p.classes.includes('Cash')) && Array.isArray(p.exclude) && (loss === null || (Number.isFinite(loss) && loss >= 0 && loss <= 1));
  const patch = (x: any) => setP({ ...p, ...x });
  const toggle = (key: string, value: string) => patch({ [key]: p[key].includes(value) ? p[key].filter((x: string) => x !== value) : [...p[key], value] });
  const field = (label: string, node: React.ReactNode, hint?: string) => (
    <div className="gaField"><span>{label}</span>{React.isValidElement(node)?React.cloneElement(node as any,{"aria-label":label}):node}{hint && <small>{hint}</small>}</div>
  );
  return (
    <main className="gaForm"><div className="gaWrap">
      <style>{`
        .gaForm{--ink:#eaf4f2;--muted:#9db7b8;--line:#29515a;--teal:#56d6bd;min-height:100vh;padding:42px 20px;color:var(--ink);background:radial-gradient(circle at 85% 0%,#124b50 0,transparent 42%),linear-gradient(145deg,#071b31,#0a2938 60%,#092d32);font:14px/1.45 Inter,ui-sans-serif,system-ui,sans-serif}
        .gaWrap{max-width:1080px;margin:auto}.gaHead{margin-bottom:28px}.gaEyebrow{color:var(--teal);font-size:11px;letter-spacing:.2em;text-transform:uppercase}.gaHead h1{font:500 34px/1.2 Georgia,serif;margin:10px 0}.gaHead p{color:var(--muted);max-width:650px}.gaGrid{display:grid;grid-template-columns:1fr 1fr;gap:18px}.gaCard{background:#0c2638cc;border:1px solid var(--line);border-radius:16px;padding:22px;box-shadow:0 18px 50px #0002}.gaCard h2{font-size:12px;letter-spacing:.13em;text-transform:uppercase;color:var(--teal);margin:0 0 18px}.gaFields{display:grid;grid-template-columns:1fr 1fr;gap:16px}.gaField{display:grid;gap:7px;color:#d7e7e5}.gaField>span{font-size:12px;color:var(--muted)}.gaField small{color:var(--muted);font-size:11px}.gaField input,.gaField select{width:100%;box-sizing:border-box;background:#071d2b;color:var(--ink);border:1px solid var(--line);border-radius:9px;padding:11px 12px;outline:none}.gaField input:focus,.gaField select:focus{border-color:var(--teal);box-shadow:0 0 0 3px #56d6bd18}.gaFull{grid-column:1/-1}.gaChecks{display:flex;flex-wrap:wrap;gap:8px}.gaCheck{cursor:pointer}.gaCheck input{position:absolute;opacity:0;pointer-events:none}.gaCheck span{display:block;border:1px solid var(--line);border-radius:999px;padding:7px 11px;color:var(--muted);font-size:12px}.gaCheck input:checked+span{background:#174a4b;border-color:var(--teal);color:#eafff9}.gaCheck input:focus-visible+span{outline:2px solid var(--teal)}.gaNote{border-left:2px solid var(--teal);padding-left:12px;color:#b8cccb;font-size:12px;margin:16px 0 0}.gaAdvanced{margin-top:18px;border:1px solid var(--line);border-radius:14px;background:#0a2232aa;overflow:hidden}.gaAdvanced summary{cursor:pointer;padding:17px 20px;list-style:none;color:#cde4df;font-weight:600}.gaAdvanced summary::-webkit-details-marker{display:none}.gaAdvanced summary:after{content:"+";float:right;color:var(--teal)}.gaAdvanced[open] summary:after{content:"−"}.gaAdvancedBody{padding:0 20px 20px}.gaActions{display:flex;align-items:center;gap:16px;margin-top:22px;flex-wrap:wrap}.gaSubmit{border:0;border-radius:10px;padding:13px 24px;background:var(--teal);color:#052b2c;font-weight:750;cursor:pointer}.gaSubmit:disabled{opacity:.45;cursor:not-allowed}.gaError{color:#ffb4a8;background:#4a252b88;border:1px solid #85464a;padding:10px 14px;border-radius:9px;margin:0 0 16px}.gaFine{color:var(--muted);font-size:11px}
        @media(max-width:760px){.gaForm{padding:26px 14px}.gaGrid,.gaFields{grid-template-columns:1fr}.gaHead h1{font-size:28px}.gaCard{padding:18px}.gaFull{grid-column:auto}}
      `}</style>
      <header className="gaHead">
        <div className="gaEyebrow">Global allocation · Research mandate</div>
        <h1>Define your investment profile</h1>
        <p>Set your objectives and constraints for a disciplined, long-horizon portfolio review. {offline?'Offline replay uses an archived mandate.':p.mode==='demo'?'Synthetic risk panel. Enter hypothetical amounts only.':'Private market panel. Numerical checks remain local.'}</p>
      </header>
      <form onSubmit={e => { e.preventDefault(); setTouched(true); if (valid && !busy) submit(); }}>
        {error && <p className="gaError" role="alert">{String(error)}</p>}
        <div className="gaGrid">
          <section className="gaCard">
            <h2>Mandate parameters</h2>
            <div className="gaFields">
              {field("Base country", <select value={p.country} onChange={e => patch({ country: e.target.value })}>{countries.map(x => <option key={x}>{x}</option>)}</select>, `Reporting currency: ${currencies[p.country] || "Select country"}`)}
              {field("Capital", <input type="number" min=".01" max="10000000000" step=".01" value={p.capital ?? ""} onChange={e => patch({ capital: e.target.value === "" ? "" : Number(e.target.value) })} />, "Up to two decimal places, maximum 10,000,000,000.")}
              {field("Target return (%)", <input type="number" min="0" max="100" step="0.01" value={p.target!=="" && Number.isFinite(target) ? +(target * 100).toFixed(6) : ""} onChange={e => patch({ target: e.target.value === "" ? "" : Number(e.target.value) / 100 })} />, "Decimal input stored as a fraction: 6.5% = 0.065.")}
              {field("Investment horizon", <select value={p.horizon} onChange={e => patch({ horizon: Number(e.target.value) })}>{[1, 3, 5, 10].map(x => <option key={x} value={x}>{x===10?"10+":x} years</option>)}</select>)}
              {field("Risk posture", <select value={p.risk} onChange={e => patch({ risk: e.target.value })}>{risks.map(x => <option key={x}>{x}</option>)}</select>)}
              {field("Strategy", <select value={p.method} onChange={e => patch({ method: e.target.value })}><option value="strategic">Strategic allocation</option><option value="goal">Goal-based allocation</option></select>)}
            </div>
          </section>
          <section className="gaCard">
            <h2>Eligible asset classes</h2>
            <div className="gaChecks">{classes.map(x => <label className="gaCheck" key={x}><input type="checkbox" checked={p.classes.includes(x)} onChange={() => toggle("classes", x)} /><span>{x}</span></label>)}</div>
            <p className="gaNote">Choose at least one eligible class. Regional restrictions and optional loss limits are available under Advanced preferences.</p>
            <div className="gaFields" style={{ marginTop: 20 }}>

            </div>
          </section>
        </div>
        <details className="gaAdvanced" open={advanced} onToggle={e => setAdvanced((e.currentTarget as HTMLDetailsElement).open)}>
          <summary>Advanced preferences</summary>
          <div className="gaAdvancedBody">
            <div className="gaFields">
              <div className="gaFull">{field("Excluded equity regions", <div className="gaChecks">{regions.map(x => <label className="gaCheck" key={x}><input type="checkbox" checked={p.exclude.includes(x)} onChange={() => toggle("exclude", x)} /><span>{registry.find((r:any)=>r.id===x)?.name||x}</span></label>)}</div>, "Exclusions apply to equity exposure; leave empty for no regional restrictions.")}</div>
              {field("Liquidity reserve (%)", <input type="number" min="0" max="100" step="0.01" value={p.liquidity == null ? "" : Number(p.liquidity) * 100} onChange={e => patch({ liquidity: e.target.value === "" ? 0 : Number(e.target.value) / 100 })} />, "Optional share retained as liquid reserves.")}
              {field("Cash reserve (%)", <input type="number" min="0" max="100" step="0.01" value={p.reserve == null ? "" : Number(p.reserve) * 100} onChange={e => patch({ reserve: e.target.value === "" ? 0 : Number(e.target.value) / 100 })} />, "Optional share retained as liquid reserves.")}
              {field("Illustrative loss screen (%)", <input type="number" min="0" max="100" step="0.01" placeholder="No limit" value={loss === null ? "" : loss * 100} onChange={e => patch({ loss: e.target.value === "" ? null : Number(e.target.value) / 100 })} />, "Optional; blank means no loss threshold.")}
            </div>
            <p className="gaNote">The optional loss screen applies to illustrative scenarios only. It is not a stop-loss order, guarantee, or forecast of actual portfolio losses.</p>
          </div>
        </details>
        <div className="gaActions">
          <button className="gaSubmit" type="submit" disabled={busy}>{busy ? "Submitting…" : offline?"View fixed offline example":"Start AI research"}</button>
          {touched && !valid && <span className="gaError" role="alert">Enter valid required values and include Cash when requesting reserves.</span>}
          <span className="gaFine">Automatic local currency: {currencies[p.country] || "Unavailable"}.</span>
        </div>
      </form>
    </div></main>
  );
}
