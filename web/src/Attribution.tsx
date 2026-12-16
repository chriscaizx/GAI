export function Attribution({ portfolio: p, fiveAsset }: { portfolio: any; fiveAsset?: boolean }) {
  const cur = (n: number) =>
    new Intl.NumberFormat(undefined, { style: "currency", currency: p.currency, maximumFractionDigits: 2 }).format(n || 0);
  const pct = (n: number) => `${((n || 0) * 100).toFixed(2)}%`;
  const max = Math.max(...p.rows.flatMap((r: any) => [r.strategic, r.weight, Math.abs(r.active)]), 0.01);
  const maxActive=Math.max(.00001,...p.rows.map((r:any)=>Math.abs(r.active)));
  const bar = (v: number, cls: string) => (
    <span className={cls} style={{ width: `${(Math.abs(v) / max) * 100}%` }} title={pct(v)} />
  );
  return (
    <div className="attr20">
      <style>{`.attr20{--navy:#17233d;--teal:#0f766e;--copper:#b76e43;--mint:#e8f5ef;--paper:#fbf8ef;box-sizing:border-box;background:linear-gradient(145deg,var(--paper),#fffdf7);color:var(--navy);font:12px/1.45 ui-sans-serif,system-ui,sans-serif;padding:16px;border-radius:18px;max-width:760px;margin:auto;overflow:hidden}.attr20 *{box-sizing:border-box}.attr20 h2{font:600 clamp(17px,4vw,24px) Georgia,serif;margin:0 0 12px}.attr20 .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(128px,1fr));gap:10px}.attr20 .row{background:#fffdf8;border:1px solid #d9e7df;border-radius:14px;padding:10px;min-width:0}.attr20 .top{display:flex;justify-content:space-between;gap:8px;font-weight:700;margin-bottom:7px}.attr20 .track{position:relative;height:18px;background:var(--mint);border-radius:99px;overflow:hidden}.attr20 .s{position:absolute;left:0;top:3px;height:6px;background:var(--teal);border-radius:99px}.attr20 .pr{position:absolute;left:0;bottom:3px;height:6px;background:var(--copper);border-radius:99px}.attr20 .zero{position:absolute;left:50%;top:0;bottom:0;width:1px;background:#9bb0a6}.attr20 .ac{position:absolute;top:5px;height:8px;background:#7c3aed;border-radius:99px}.attr20 details{margin-top:7px}.attr20 summary{cursor:pointer;color:var(--teal);font-weight:700}.attr20 dl{display:grid;grid-template-columns:1fr auto;gap:3px 8px;margin:7px 0 0}.attr20 dd{margin:0;text-align:right}.attr20 .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(128px,1fr));gap:10px;margin-top:14px}.attr20 .sc{background:var(--mint);border:1px solid #cfe4da;border-radius:14px;padding:11px;min-width:0}.attr20 .sc b{display:block;color:var(--teal);margin-bottom:5px}.attr20 .sc span{display:block;white-space:normal}.attr20 .loss{color:var(--copper);font-weight:700}.attr20 .legend{display:flex;flex-wrap:wrap;gap:10px;margin:8px 0 12px;color:#425068}.attr20 i{width:10px;height:10px;border-radius:3px;display:inline-block;margin-right:4px}`}</style>
      <h2>Portfolio Attribution</h2>
      <div className="legend">
        <span><i style={{ background: "#0f766e" }} />Strategic</span>
        <span><i style={{ background: "#b76e43" }} />Target</span>
        <span><i style={{ background: "#7c3aed" }} />Active</span>
      </div>
      <div className="grid">
        {p.rows.filter((r:any)=>!fiveAsset||!['IG','REIT'].includes(r.id)).map((r: any) => (
          <article className="row" key={r.id}>
            <div className="top"><span>{r.name}</span><span>{pct(r.weight)}</span></div>
            <div className="track" aria-label={`strategic ${pct(r.strategic)}, target ${pct(r.weight)}`}>
              {bar(r.strategic, "s")}{bar(r.weight, "pr")}
            </div>
            <div className="track" style={{ marginTop: 4 }} aria-label={`active ${pct(r.active)}`}>
              <i className="zero" />
              <span className="ac" style={r.active >= 0 ? { left: "50%", width: `${(r.active / maxActive) * 50}%` } : { right: "50%", width: `${(-r.active / maxActive) * 50}%` }} />
            </div>
            <details>
              <summary>Δ {pct(r.active)} · {cur(r.amount)}</summary>
              <dl>
                <dt>Strategic</dt><dd>{pct(r.strategic)}</dd><dt>Proposed Δ</dt><dd>{pct(r.proposed)}</dd><dt>Approved Δ</dt><dd>{pct(r.active)}</dd><dt>Implementation</dt><dd>{cur(r.implementationAmount)}</dd>
                <dt>Implemented</dt><dd>{pct(r.implemented)}</dd>
                </dl><p>{r.impact}</p>
            </details>
          </article>
        ))}
      </div>
      <h3>Implementation outlook · 12-month scenarios</h3><div className="cards">
        {p.scenarios.map((s: any) => (
          <article className="sc" key={s.name}>
            <b>{s.name}</b>
            <span>{s.assumptions}</span>
            <dl>
              <dt>Return</dt><dd>{pct(s.returnRate)}</dd>
              <dt>Value</dt><dd>{cur(s.value)}</dd>
              <dt>Loss</dt><dd className="loss">{cur(s.loss)}</dd>
            </dl>
          </article>
        ))}
      </div>
    </div>
  );
}
