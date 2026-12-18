type MarketTrend = {
  label: string; return3m: number; return6m: number; fromDate: string;
  toDate: string; currency: string; proxies: string[]; basis: string; source: string;
};
const pct = (value: number) => `${(100 * value).toFixed(1)}%`;
export function Matrix({views, marketTrends, title="Asset ratings and market trends"}:{views:any[]; marketTrends?:Record<string,MarketTrend>; title?:string}) {
  const steps=[-2,-1,0,1,2], labels=["Strong underweight","Underweight","Neutral","Overweight","Strong overweight"];
  const color=s=>["#b87333","#d59b68","#8a94a6","#5bb6a8","#0f8b8d"][s+2];
  return <div className="mat20">
    <style>{`.mat20{--ink:#17202a;--mut:#667085;--line:#e6eaf0;--bg:#fff;font:13px/1.45 Inter,Arial,sans-serif;color:var(--ink);min-width:0;max-width:980px;margin:16px auto;background:var(--bg);border:1px solid var(--line);border-radius:14px;overflow:hidden}.mat20 *{box-sizing:border-box}.mat20 .head{display:flex;justify-content:space-between;gap:12px;padding:16px 18px;border-bottom:1px solid var(--line)}.mat20 h2{margin:0;font-size:15px}.mat20 .sub{color:var(--mut);font-size:12px;margin-top:3px}.mat20 .scale{display:grid;grid-template-columns:repeat(5,1fr);gap:4px;padding:12px 18px;border-bottom:1px solid var(--line)}.mat20 .chip{border-radius:8px;padding:7px 6px;text-align:center;color:#fff;font-size:11px;font-weight:650}.mat20 .card{border-bottom:1px solid var(--line);padding:14px 18px}.mat20 .top{display:flex;align-items:center;justify-content:space-between;gap:12px}.mat20 .asset{font-weight:700}.mat20 .meta{color:var(--mut);font-size:12px}.mat20 .bar{height:8px;background:#f1f4f8;border-radius:99px;display:grid;grid-template-columns:repeat(5,1fr);gap:3px;margin:10px 0}.mat20 i{height:8px;border-radius:99px;background:#edf0f4}.mat20 i.on{background:var(--c)}.mat20 details{margin-top:8px}.mat20 summary{cursor:pointer;color:#344054;font-weight:650}.mat20 .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:10px}.mat20 .cell{background:#f8fafc;border:1px solid var(--line);border-radius:10px;padding:9px}.mat20 .k{font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.04em;font-weight:700}.mat20 .v{margin-top:3px}.mat20 ul{margin:6px 0 0;padding-left:18px}.mat20 .wide{grid-column:1/-1}@media(max-width:560px){.mat20 .head,.mat20 .top{flex-direction:column;align-items:flex-start}.mat20 .grid{grid-template-columns:1fr}.mat20 .scale{grid-template-columns:1fr 1fr}.mat20 .chip:nth-child(3){grid-column:1/-1}}`}</style>
    <div className="head"><div><h2>{title}</h2><div className="sub">12-month forward view · relative to strategic allocation</div></div><div className="sub">Score: −2 to +2 · Not rated = insufficient evidence</div></div>
    {views.length > 0 && views.every(v => v.score == null) &&
      <p className="sub">The committee withheld fundamental ratings because the available evidence was insufficient for this scope.</p>}
    <div className="scale">{steps.map((s,i)=><div key={s} className="chip" >{labels[i]||s}</div>)}</div>
    {views.map((v,idx)=>{
      const trend=marketTrends?.[v.asset];
      const decision=v.ratingDecision;
      const notRated=v.score===null||v.score===undefined;
      const c=notRated?"#667085":color(v.score);
      return <article className="card" key={v.asset+idx} style={{["--c" as any]:c}}>
        <div className="top"><div><div className="asset">{v.asset === "UST" ? "US Treasury · IEF sleeve" : v.asset}</div><div className="meta">{notRated ? 'No active view' : `Confidence ${v.confidence}${v.expiry ? ` · Expiry ${v.expiry}` : ""}`}</div></div><strong style={{color:c}}>{notRated?(decision?.status==="MACRO_ONLY"?"Macro view only":"Not rated"):steps[v.score+2]===0?"Neutral":labels[v.score+2]||labels[0]}</strong></div>
        <div className="bar" role="img" aria-label={notRated?"not rated":`score ${v.score}`}>{steps.map(s=><i key={s} className={!notRated&&s===v.score?"on":""}/>)}</div>
        {v.ratingBasis && <p className="meta">{v.ratingBasis.replaceAll("_", " ")}</p>}
        {v.scope && <p className="meta">{v.scope}</p>}
        {v.allocationDecision && <p className="meta">{v.allocationDecision}</p>}
        {decision && <p className="meta">{decision.reason}</p>}
        {v.quality?.evidenceCoverage?.scope && <p className="meta">Evidence scope · {v.quality.evidenceCoverage.scope} · {v.asof}</p>}
        {v.quality?.ratingWithheld && <p className="meta">{v.quality.ratingWithheld.reason}</p>}
        {marketTrends && <div className="cell">
          <div className="k">Market trend rating</div>
          {trend ? <>
            <strong>{trend.label}</strong> · 3M {pct(trend.return3m)} · 6M {pct(trend.return6m)} · {trend.currency}
            <p className="meta">{trend.fromDate} to {trend.toDate} · {trend.source} · {trend.proxies.join(', ')}</p>
            <p className="meta">{trend.basis}. Historical price signal for eligible proxies. Separate from tactical allocation.</p>
          </> : <p className="meta">Unavailable for this asset class or mandate.</p>}
        </div>}
        <details><summary>View rationale, evidence & risk</summary>
          <div className="grid">
            <div className="cell"><div className="k">Thesis</div><div className="v">{v.thesis}</div></div>
            <div className="cell"><div className="k">Macro</div><div className="v">{v.macro}</div>{v.quality?.evidenceCoverage?.state==="macro" && <p className="meta">Macro transmission evidence only</p>}</div>
            <div className="cell"><div className="k">Valuation</div><div className="v">{v.valuation}</div></div>
            <div className="cell"><div className="k">Catalyst</div><div className="v">{v.catalyst}</div></div>
            <div className="cell"><div className="k">Risk</div><div className="v">{v.risk}</div></div>
            <div className="cell"><div className="k">Invalidation</div><div className="v">{v.invalidate}</div></div>
            <div className="cell"><div className="k">Evidence gaps</div><div className="v">{v.limits}</div></div>
            {v.quality&&<div className="cell wide"><b>Evidence quality</b><p>{v.quality.reasons.join(' · ')||'Direct indicators and distinct drivers'}</p><p>Counterevidence · {v.quality.contrary.join(', ')||'None cited'}</p><p>Fresh · {v.quality.freshness.join(', ')||'None'} · {v.quality.sourceQuality.join(', ')}</p><p>Assumption · {v.quality.assumption}</p></div>}
            <div className="cell wide"><div className="k">Evidence</div><ul>{v.evidence.map((e:string,i:number)=><li key={i}>{e}</li>)}</ul></div>
          </div>
        </details>
      </article>
    })}
  </div>
}
