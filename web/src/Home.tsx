import { useMemo, useState } from "react";
import { ArrowDown, ArrowUp, ArrowUpRight, RefreshCw, Sparkles } from "lucide-react";

const PERIODS = ["1W", "1M", "6M", "1Y"] as const;
const pct = (v: number | null | undefined, basis?: string) =>
  v == null ? "Unavailable" : basis === "Yield" ? `${v > 0 ? "+" : ""}${v.toFixed(1)} bp` : `${v > 0 ? "+" : ""}${(v * 100).toFixed(2)}%`;
const price = (v: number | null | undefined, ccy?: string) => v == null ? "Unavailable" : `${v.toLocaleString(undefined, { maximumFractionDigits: 4 })} ${ccy || ""}`;

export function Home({ market, start, refresh, busy, error }: any) {
  const [period, setPeriod] = useState<(typeof PERIODS)[number]>("1M");
  const [asset, setAsset] = useState("All");
  const [sort, setSort] = useState<"name" | "change">("change");
  const [desc, setDesc] = useState(true);
  const unavailable=(market?.instruments||[]).filter((x:any)=>x.status==="Unavailable" && (asset==="All"||asset===x.assetClass));
  const rows = useMemo(() => {
    const list = (market?.instruments || []).filter((x: any) => x.status!=="Unavailable" && (asset === "All" || x.assetClass === asset));
    return [...list].sort((a: any, b: any) => {
      if(sort==="change" && (a.basis==="Yield")!==(b.basis==="Yield"))return a.basis==="Yield"?1:-1;
      const av = sort === "name" ? a.name : a.changes?.[period];
      const bv = sort === "name" ? b.name : b.changes?.[period];
      if (av == null) return 1; if (bv == null) return -1;
      return (typeof av === "string" ? av.localeCompare(bv) : av - bv) * (desc ? -1 : 1);
    });
  }, [market, asset, period, sort, desc]);
  const classes = ["All", ...new Set<string>((market?.instruments || []).map((x: any) => x.assetClass))];
  const dates = (key: string) => [...new Set<string>((market?.instruments || []).map((x: any) => x[key]).filter(Boolean))].join(" · ") || "Unavailable";
  const macro = (market?.instruments || []).filter((x: any) => x.price!=null && (x.basis==="Yield"||x.assetClass==="FX")).sort((a:any,b:any)=>Number(b.basis==="Yield")-Number(a.basis==="Yield")).slice(0, 5);

  return <div className="gaHome">
    <style>{`
      .gaHome{--navy:#0a1930;--ink:#10213a;--muted:#64748b;--line:#dfe6ee;--paper:#f4f7fa;--green:#087f68;--red:#b64747;font-family:Inter,ui-sans-serif,system-ui,sans-serif;color:var(--ink);background:var(--paper);line-height:1.45}
      .gaHome *{box-sizing:border-box}.gaHome button,.gaHome select{font:inherit}.gaHome button{cursor:pointer}.gaHome button:focus-visible,.gaHome select:focus-visible{outline:2px solid #5ba7ff;outline-offset:3px}
      .gaHome .hero{position:relative;isolation:isolate;overflow:hidden;background:var(--navy);color:#fff;padding:34px max(28px,calc((100vw - 1180px)/2)) 70px;min-height:420px}
      .gaHome .brand{display:flex;align-items:center;gap:11px;font-size:13px;letter-spacing:.17em;text-transform:uppercase;font-weight:650}.gaHome .mark{width:27px;height:27px;border:1px solid #8fb5d7;border-radius:50%;position:relative}.gaHome .mark:before,.gaHome .mark:after{content:"";position:absolute;inset:5px;border:1px solid #8fb5d7;border-radius:50%}.gaHome .mark:after{inset:11px;background:#d5b778;border:0}
      .gaHome .hero-copy{position:relative;z-index:2;max-width:690px;margin-top:76px}.gaHome .eyebrow{color:#a9bed3;font-size:11px;letter-spacing:.18em;text-transform:uppercase;margin-bottom:20px}.gaHome h1{font-family:Georgia,'Times New Roman',serif;font-weight:400;font-size:clamp(40px,5.6vw,70px);line-height:1.04;letter-spacing:-.035em;margin:0 0 25px}.gaHome h1 em{color:#d8c294;font-weight:400}.gaHome .mission{color:#bdcad8;max-width:570px;font-size:16px;line-height:1.75;margin:0 0 32px}.gaHome .cta{display:inline-flex;align-items:center;gap:12px;border:0;background:#e4d2aa;color:#13243a;padding:15px 21px;border-radius:3px;font-weight:700;font-size:14px;transition:.2s}.gaHome .cta:hover{background:#f1e3c5;transform:translateY(-1px)}.gaHome .cta:disabled{opacity:.55;cursor:wait}
      .gaHome .orbit{position:absolute;right:-4%;top:2%;width:55%;height:100%;z-index:1;opacity:.62}.gaHome .fine{fill:none;stroke:#7694b1;stroke-width:.65}.gaHome .dot{fill:#d8c294}.gaHome .hero-foot{position:absolute;bottom:25px;left:max(28px,calc((100vw - 1180px)/2));right:max(28px,calc((100vw - 1180px)/2));display:flex;justify-content:space-between;color:#7f98b1;font-size:10px;letter-spacing:.12em;text-transform:uppercase;border-top:1px solid #ffffff1c;padding-top:17px}
      .gaHome main{max-width:1180px;margin:18px auto 50px;padding:0 28px}.gaHome .pulse{background:#fff;border:1px solid #e4eaf0;box-shadow:0 16px 45px #0a19300c;border-radius:6px;overflow:hidden}.gaHome .pulse-head{padding:25px 27px 20px;display:flex;align-items:flex-start;justify-content:space-between;gap:18px}.gaHome h2{font-family:Georgia,serif;font-size:27px;font-weight:400;margin:0 0 5px;letter-spacing:-.02em}.gaHome .sub{font-size:12px;color:var(--muted)}.gaHome .refresh{display:flex;gap:8px;align-items:center;background:#fff;border:1px solid var(--line);border-radius:4px;padding:9px 12px;color:#36506b;font-size:12px}.gaHome .refresh:hover{background:#f6f9fc}.gaHome .refresh svg{width:14px}.gaHome .busy{animation:spin 1s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}
      .gaHome .controls{display:flex;flex-wrap:wrap;gap:12px;align-items:center;padding:0 27px 19px}.gaHome .tabs{display:flex;border:1px solid var(--line);border-radius:4px;overflow:hidden}.gaHome .tabs button{border:0;background:#fff;color:#6b7d91;padding:8px 14px;font-size:11px;font-weight:650}.gaHome .tabs button.on{background:var(--navy);color:#fff}.gaHome select{border:1px solid var(--line);border-radius:4px;background:#fff;color:#39506a;padding:8px 28px 8px 10px;font-size:12px}.gaHome .sort{margin-left:auto;border:0;background:none;color:#61748a;font-size:11px;display:flex;gap:5px;align-items:center}.gaHome .sort svg{width:13px}
      .gaHome .table-wrap{overflow-x:auto}.gaHome table{border-collapse:collapse;width:100%;min-width:820px;font-size:12px}.gaHome th{text-align:left;background:#f7f9fb;color:#748498;font-size:9px;letter-spacing:.12em;text-transform:uppercase;font-weight:650;padding:12px 16px;border-top:1px solid #edf1f5;border-bottom:1px solid #e7edf2;white-space:nowrap}.gaHome th:first-child,.gaHome td:first-child{padding-left:27px}.gaHome th:last-child,.gaHome td:last-child{padding-right:27px}.gaHome td{padding:15px 16px;border-bottom:1px solid #edf1f5;vertical-align:middle}.gaHome tr:last-child td{border-bottom:0}.gaHome .asset{font-weight:650;color:#19334f;min-width:155px}.gaHome .class{display:block;color:#8794a4;font-size:10px;margin-top:3px}.gaHome .num{font-variant-numeric:tabular-nums;white-space:nowrap}.gaHome .change{font-weight:650;min-width:130px}.gaHome .positive{color:var(--green)}.gaHome .negative{color:var(--red)}.gaHome .flat{color:#738196}.gaHome .bar{height:3px;background:#edf1f4;margin-top:7px;width:94px;position:relative}.gaHome .bar i{position:absolute;top:0;bottom:0;left:50%;background:currentColor;opacity:.55}.gaHome .source{max-width:180px;color:#65778c;font-size:10px}.gaHome .status{display:inline-flex;align-items:center;gap:5px;white-space:nowrap;font-size:10px;color:#526b82}.gaHome .status:before{content:"";width:5px;height:5px;border-radius:50%;background:#6b9b88}.gaHome .unavailable{color:#98a3af;font-weight:400}.gaHome .empty{padding:45px;text-align:center;color:#718096}.gaHome .warning,.gaHome .error{padding:12px 27px;font-size:12px;background:#fff8e9;color:#80602a;border-top:1px solid #f0e3c8}.gaHome .error{background:#fff1f1;color:#984444}.gaHome .provenance{display:grid;grid-template-columns:repeat(2,1fr);gap:10px 25px;padding:20px 27px;background:#fafbfd;border-top:1px solid #e8edf2;color:#728196;font-size:10px}.gaHome .provenance b{color:#40566e;font-weight:600}.gaHome .disclaimer{padding:17px 27px;border-top:1px solid #e8edf2;color:#8a96a3;font-size:10px}
      .gaHome .macro{margin-top:25px;display:grid;grid-template-columns:1.15fr repeat(5,1fr);background:#fff;border:1px solid #e1e8ef;border-radius:6px;overflow:hidden}.gaHome .macro-title{padding:21px 23px;background:#0e233d;color:#fff}.gaHome .macro-title span{font-size:9px;letter-spacing:.16em;text-transform:uppercase;color:#91a8c0}.gaHome .macro-title strong{display:block;font-family:Georgia,serif;font-size:21px;font-weight:400;margin-top:7px}.gaHome .metric{padding:19px 18px;border-left:1px solid #e8edf2;min-width:0}.gaHome .metric small{display:block;color:#7a8a9d;font-size:9px;text-transform:uppercase;letter-spacing:.08em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.gaHome .metric b{display:block;font-size:18px;font-weight:550;margin:7px 0 3px;font-variant-numeric:tabular-nums}.gaHome .metric span{font-size:10px;color:#718399}.gaHome .note{color:#7b8794;font-size:11px;margin:18px 3px;line-height:1.7}
      @media(max-width:900px){.gaHome .macro{grid-template-columns:repeat(3,1fr)}.gaHome .macro-title{grid-column:1/-1}.gaHome .metric:nth-child(5){border-left:0}.gaHome .orbit{right:-25%;width:85%;opacity:.38}.gaHome .hero{min-height:450px}.gaHome .provenance{grid-template-columns:1fr}}
      @media(max-width:600px){.gaHome .hero{padding:25px 21px 65px;min-height:455px}.gaHome .hero-copy{margin-top:60px}.gaHome .hero-foot{left:21px;right:21px;display:block}.gaHome .hero-foot span{display:block;margin-top:5px}.gaHome main{padding:0 14px;margin-top:-28px}.gaHome .pulse-head{padding:21px 18px 17px}.gaHome .controls{padding:0 18px 17px}.gaHome .sort{margin-left:0}.gaHome .provenance{padding:18px}.gaHome .disclaimer{padding:16px 18px}.gaHome .macro{grid-template-columns:repeat(2,1fr)}.gaHome .metric{border-top:1px solid #e8edf2}.gaHome .metric:nth-child(odd){border-left:0}.gaHome .orbit{top:4%;right:-55%;width:120%}}
      @media(prefers-reduced-motion:reduce){.gaHome *{animation:none!important;transition:none!important}}
    `}</style>
    <header className="hero">
      <svg className="orbit" viewBox="0 0 700 480" aria-hidden="true">
        <g className="fine"><ellipse cx="385" cy="235" rx="270" ry="116" transform="rotate(-24 385 235)"/><ellipse cx="385" cy="235" rx="210" ry="205" transform="rotate(31 385 235)"/><ellipse cx="385" cy="235" rx="325" ry="180" transform="rotate(12 385 235)"/><circle cx="385" cy="235" r="67"/><path d="M75 238h610M385 20v430M150 80l470 310M145 390 620 80" strokeDasharray="2 8"/><circle cx="385" cy="235" r="12"/></g>
        <circle className="dot" cx="627" cy="129" r="4"/><circle className="dot" cx="184" cy="347" r="3"/><circle className="dot" cx="470" cy="40" r="2.5"/>
      </svg>
      <div className="brand"><span className="mark"/>Global Allocation AI</div>
      <div className="hero-copy">
        <div className="eyebrow">Capital, considered globally</div>
        <h1>Clarity for a world<br/>of <em>moving capital.</em></h1>
        <p className="mission">Build a global portfolio around your goals. Our research team weighs macro evidence and asset risks against your constraints.</p>
        <button className="cta" onClick={() => start?.()} ><Sparkles size={16}/>Start Your Allocation Analysis{!busy && <ArrowUpRight size={17}/>}</button>
      </div>
      <div className="hero-foot"><span>Evidence-led portfolio intelligence</span><span>Public markets · Transparent basis · No execution</span></div>
    </header>
    <main>
      <section className="pulse" aria-labelledby="pulse-title">
        <div className="pulse-head"><div><h2 id="pulse-title">Market pulse</h2><div className="sub">{market?.label || 'Waiting for data'}</div></div><button className="refresh" onClick={() => refresh?.()} disabled={busy}><RefreshCw className={busy ? "busy" : ""}/>{busy ? "Refreshing" : "Refresh data"}</button></div>
        <div className="controls">
          <div className="tabs" aria-label="Return period">{PERIODS.map(p => <button key={p} className={period === p ? "on" : ""} aria-pressed={period === p} onClick={() => setPeriod(p)}>{p}</button>)}</div>
          <select aria-label="Asset class filter" value={asset} onChange={e => setAsset(e.target.value)}>{classes.map(c => <option key={c}>{c}</option>)}</select>
          <button className="sort" onClick={() => { if (sort === "change") setDesc(!desc); else { setSort("change"); setDesc(true); } }}>{sort === "change" ? `Sorted within units · ${period}` : "Sort by return"}{desc ? <ArrowDown/> : <ArrowUp/>}</button>
        </div>
        <div className="table-wrap"><table>
          <thead><tr><th><button className="sort" onClick={() => { if(sort==="name")setDesc(!desc);else{setSort("name");setDesc(false);} }}>Instrument</button></th><th>Level / yield</th><th>{period} change / yield move</th><th>Source & basis</th><th>Observation / retrieved</th><th>Status</th></tr></thead>
          <tbody>{rows.map((x: any) => {
            const v = x.changes?.[period]; const n = v == null ? 0 : Math.max(-1, Math.min(1, x.basis === "Yield" ? v / 20 : v * 8));
            return <tr key={x.id}><td className="asset">{x.name}<span className="class">{x.assetClass}</span></td><td className="num">{price(x.price, x.basis==="Yield"?"%":x.currency)}</td><td className={`change num ${v == null ? "unavailable" : v > 0 ? "positive" : v < 0 ? "negative" : "flat"}`}>{pct(v, x.basis)}{v != null && <div className="bar"><i style={{ width: `${Math.abs(n) * 50}%`, left: n < 0 ? `${50 - Math.abs(n) * 50}%` : "50%" }}/></div>}</td><td className="source">{x.source || "Unavailable"}<br/><span>{x.basis || "Basis unavailable"}</span></td><td className="source">{x.observation || "Unavailable"}<br/>{x.starts?.[period] && <>From {x.starts[period]}<br/></>}Retrieved {x.retrieved || "Unavailable"}</td><td><span className="status">{x.status || "Unavailable"}</span></td></tr>;
          })}</tbody>
        </table>{!rows.length && <div className="empty">No instruments available for this filter.</div>}</div>
        {unavailable.length>0&&(<details style={{ margin: "10px 0", border: "1px solid #d7e3ec", borderRadius: 10, background: "#f4f8fb", color: "#12324a", fontFamily: "inherit" }}>
  <summary aria-label={`${unavailable.length} unavailable assets`} style={{ cursor: "pointer", padding: "10px 12px", color: "#087f8c", fontWeight: 650, fontSize: 14 }}>
    Unavailable assets ({unavailable.length})
  </summary>
  {unavailable.length ? (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 190px), 1fr))", gap: 8, padding: "0 12px 12px" }}>
      {unavailable.map((a, i) => (
        <div key={a.id ?? `${a.name}-${i}`} style={{ padding: "8px 10px", background: "#fff", border: "1px solid #e1ebf1", borderRadius: 8, minWidth: 0 }}>
          <div style={{ color: "#087f8c", fontWeight: 650, fontSize: 13, overflowWrap: "anywhere" }}>{a.name}</div>
          <div style={{ fontSize: 12, lineHeight: 1.35 }}>
            {a.assetClass ? `${a.assetClass}: ` : ""}No verified current observation available
          </div>
        </div>
      ))}
    </div>
  ) : (
    <div style={{ padding: "0 12px 12px", fontSize: 12 }}>No unavailable assets.</div>
  )}
</details>
)}
        {market?.warning && <div className="warning">{market.warning}</div>}{error && <div className="error">{String(error)}</div>}
        <div className="provenance"><span><b>Observation dates:</b> {dates("observation")}</span><span><b>Retrieval dates:</b> {dates("retrieved")}</span><span><b>FX convention:</b> units per EUR; returns shown in the instrument’s stated basis.</span><span><b>Yield changes:</b> basis points; other changes: decimals formatted as percentages.</span></div>
        <div className="disclaimer">Unavailable means no value was supplied. {market?.instruments?.some((x:any)=>x.assetClass==='FX')?'Rate and FX references: ECB statistics and U.S. Treasury. FX changes use units per euro. Treasury changes are basis points, not bond returns. ETF changes use their stated adjusted-close basis.':'Monthly estimates and historical fixtures are for education only.'}</div>
      </section>
      <section className="macro" aria-label="Macro indicators">
        <div className="macro-title"><span>Context / macro lens</span><strong>Signals behind allocation</strong></div>
        {macro.length ? macro.map((x: any) => <div className="metric" key={x.id} title={`${x.source || "Source unavailable"} · ${x.observation || "Observation unavailable"}`}><small>{x.name}</small><b className={x.price == null ? "unavailable" : ""}>{price(x.price, x.basis==="Yield"?"%":x.currency)}</b><span>{period}: {pct(x.changes?.[period], x.basis)}</span></div>) : <div className="metric"><small>Macro indicators</small><b className="unavailable">Unavailable</b><span>No macro observations supplied</span></div>}
      </section>
      <p className="note">Educational research only. Source observations may be delayed.</p>
    </main>
  </div>;
}
