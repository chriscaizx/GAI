import React, { useMemo, useState } from "react";

export function Pulse({ market, refresh, busy }: { market: any; refresh: () => void; busy: boolean }) {
  const [period, setPeriod] = useState<string>("1M");
  const [sort, setSort] = useState<"ret" | "name">("ret");
  const [ac, setAc] = useState("All");
  const meta = market.meta || {};
  const rows: any[] = (market.periods?.[period] || []).map((v:any,i:number)=>({...v,id:meta.registry[i].id}));
  const classes:string[] = ["All", ...Array.from(new Set<string>((meta.registry || []).map((r: any) => r.assetClass)))];
  const name = (id: string) => meta.registry?.find((r: any) => r.id === id)?.name || id;
  const data = useMemo(() => rows
    .filter(r => ac === "All" || meta.registry?.find((x: any) => x.id === r.id)?.assetClass === ac)
    .map(r => ({ ...r, ret: r.value == null ? null : Number(r.value) }))
    .sort((a, b) => sort === "name" ? name(a.id).localeCompare(name(b.id)) : (b.ret ?? -999) - (a.ret ?? -999)),
    [rows, ac, sort, period]);
  const max = Math.max(.01, ...data.map(d => Math.abs(d.ret ?? 0)));
  const p = "1W,1M,6M,1Y".split(",").filter(k => market.periods?.[k]);
  const syn = meta.mode === "demo";
  const S: Record<string, React.CSSProperties> = {
    wrap: { width: "100%", boxSizing: "border-box", padding: 20, fontFamily: "Inter,system-ui,sans-serif", color: "#102d3c", background: "linear-gradient(135deg,#f7fbfa,#fff)" },
    card: { border: "1px solid #d8e5e3", borderRadius: 16, padding: 18, background: "#fff", boxShadow: "0 10px 30px rgba(16,45,60,.08)", overflow: "hidden" },
    top: { display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center", justifyContent: "space-between", marginBottom: 12 },
    h: { margin: 0, fontSize: 20, color: "#102d3c", display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" },
    pill: { fontSize: 11, padding: "3px 8px", borderRadius: 999, background: syn ? "#fff3dc" : "#e4f3f1", color: syn ? "#9a5b00" : "#007e73", fontWeight: 700 },
    ctrl: { display: "flex", gap: 6, flexWrap: "wrap" },
    btn: { border: "1px solid #bcd4d1", background: "#fff", color: "#102d3c", borderRadius: 10, padding: "7px 10px", cursor: "pointer", fontSize: 12, fontWeight: 650 },
    row: { display: "grid", gridTemplateColumns: "minmax(92px,1.25fr) 3fr minmax(76px,.9fr)", gap: 10, alignItems: "center", padding: "9px 0", borderBottom: "1px solid #edf2f2", minWidth: 0 },
    lab: { minWidth: 0, fontSize: 13, fontWeight: 700, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "normal" },
    sub: { fontSize: 10, color: "#667982", fontWeight: 500, marginTop: 2 },
    track: { position: "relative", height: 18, background: "#eef4f3", borderRadius: 999, overflow: "hidden" },
    zero: { position: "absolute", left: "50%", top: 0, bottom: 0, width: 1, background: "#9bb3b0" },
    bar: { position: "absolute", top: 3, height: 12, borderRadius: 999, transition: "width .45s ease, left .45s ease, background .3s" },
    val: { textAlign: "right", fontSize: 13, fontWeight: 750, fontVariantNumeric: "tabular-nums" },
    meta: { display: "flex", flexWrap: "wrap", gap: 8, fontSize: 11, color: "#546973", marginTop: 12 },
    chip: { background: "#f1f6f5", border: "1px solid #dce8e6", borderRadius: 999, padding: "4px 8px" },
    macro: { display: "flex", gap: 6, flexWrap: "wrap", marginTop: 10 },
  };
  return <div className="p11-wrap" style={S.wrap}>
    <div style={S.card}>
      <div style={S.top}>
        <h2 style={S.h}>Market Pulse <span style={S.pill}>{syn ? "SYNTHETIC" : "PRIVATE · DAILY"}</span></h2>
        <div style={S.ctrl}>
          <select style={S.btn} aria-label="Filter asset class" value={ac} onChange={e => setAc(e.target.value)}>{classes.map(c => <option key={c}>{c}</option>)}</select>
          <button style={S.btn} onClick={() => setSort(sort === "ret" ? "name" : "ret")}>Sort: {sort === "ret" ? "Return" : "Name"}</button>
          {!syn && <button style={{ ...S.btn, background: busy ? "#dcecea" : "#007e73", color: "#fff", borderColor: "#007e73" }} disabled={busy} onClick={refresh}>{busy ? "Refreshing…" : "Refresh"}</button>}
        </div>
      </div>
      <div style={{ ...S.ctrl, marginBottom: 12 }}>{p.map(k => <button key={k} style={{ ...S.btn, background: k === period ? "#102d3c" : "#fff", color: k === period ? "#fff" : "#102d3c" }} onClick={() => setPeriod(k as any)}>{k}</button>)}</div>
      <div>
        {data.map(d => {
          const w = d.ret == null ? 0 : Math.abs(d.ret) / max * 48;
          const pos = (d.ret ?? 0) >= 0;
          return <div key={d.id} className="pulse-row" style={S.row}>
            <div style={{ minWidth: 0 }}><div style={S.lab} title={name(d.id)}>{name(d.id)}</div><div style={S.sub}>{d.start ? d.start+' to '+d.end : 'Unavailable'} {d.status!=='ok'&&d.status}</div></div>
            <div style={S.track}><div style={S.zero} /><div style={{ ...S.bar, left: pos ? "50%" : `${50 - w}%`, width: `${w}%`, background: d.ret == null ? "#c8d2d1" : pos ? "#007e73" : "#c65642" }} /></div>
            <div style={{ ...S.val, color: d.ret == null ? "#7b8b91" : pos ? "#007e73" : "#b44534" }}>{d.ret == null ? `No data · ${d.status}` : `${pos ? "+" : ""}${(d.ret * 100).toFixed(2)}%`}</div>
          </div>;
        })}
      </div>
      <div style={S.meta}>
        <span style={S.chip}>{meta.currency} terms</span><span style={S.chip}>Source: {meta.source}</span><span style={S.chip}>{syn?'Synthetic cutoff':'Last successful refresh'} · {meta.updated}</span><span style={S.chip}>Status: {meta.status}</span><span style={S.chip}>Basis: {meta.basis}</span><span style={S.chip}>{meta.observation}</span>
      </div>
      {!!market.macro?.length && <div style={S.macro}>{market.macro.map((m: string) => <span key={m} style={S.chip}>{m}</span>)}</div>}
    </div>
    <style>{`@media(max-width:480px){.p11-wrap{padding:10px!important}.p11-wrap [style*="grid-template-columns"]{grid-template-columns:96px 1fr 64px!important;gap:6px!important}.p11-wrap [style*="font-size: 20px"]{font-size:17px!important}.p11-wrap button,.p11-wrap select{padding:6px 8px!important}}`}</style>
  </div>;
}
