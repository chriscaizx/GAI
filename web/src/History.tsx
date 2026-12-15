import React, { useState } from 'react';
import Chart from './ResponsiveChart';

const WINS = ['1Y','3Y','5Y','10Y','Max'] as const;
const COL = ['#ff8a3d','#3ddad7','#7db4ff'];
const fmt = (x:any,d=2)=> x==null || isFinite(x)==false ? '—' : Number(x).toFixed(d);
const pct = (x:any)=> x==null || isFinite(x)==false ? '—' : (x*100).toFixed(2)+'%';

export function History({z}:{z:any}) {
  const [mode,setMode] = useState<'simulation'|'walk'>('simulation');
  const [win,setWin] = useState<string>('Max');
  const h = z.history || {};
  const group = h[mode] || {};
  const w = group[win] || group.Max;
  const names = z.meta?.names || {};
  const labels = ['Portfolio', z.meta?.benchmark || 'Domestic', 'Global 60/40'];
  const rows = w?.series || [];
  const avail = (k:string)=> !!group[k];
  const base = (i:number)=> w?.series?.[i] || null;
  const line = (i:number)=>({
    name: labels[i], type:'line', data: base(i)?.nav || [], smooth:false,
    symbol:'none', lineStyle:{width:2.2,color:COL[i]}, itemStyle:{color:COL[i]},
    emphasis:{focus:'series'}
  });
  const draw = (i:number)=>({
    name: labels[i], type:'line', data:(base(i)?.draw||[]).map(v=>v==null?null:+(v*100).toFixed(3)),
    symbol:'none', lineStyle:{width:1.8,color:COL[i]}, itemStyle:{color:COL[i]}, areaStyle:{color:COL[i],opacity:.08}
  });
  const axis = {type:'category',data:w?.dates||[],boundaryGap:false,axisLabel:{color:'#9fb6c7',fontSize:10,formatter:(x:string)=>x.slice(0,7),hideOverlap:true},axisLine:{lineStyle:{color:'#234154'}},axisTick:{show:false}};
  const val = (suffix='')=>({type:'value',splitNumber:4,scale:true,axisLabel:{color:'#9fb6c7',fontSize:10,formatter:`{value}${suffix}`},splitLine:{lineStyle:{color:'rgba(120,170,190,.12)'}}});
  const tip = {valueFormatter:(v:number)=>v.toFixed(2),trigger:'axis',backgroundColor:'#071b27',borderColor:'#1e5460',textStyle:{color:'#d8edf2',fontSize:11},confine:true};
  const grid = {left:46,right:36,top:18,bottom:42};
  const metrics = ['nav','cumulative','cagr','vol','dd','sharpe','calmar'];
  const mname:Record<string,string>={nav:'Latest NAV',draw:'Drawdown',cumulative:'Cumulative',cagr:'CAGR',vol:'Volatility',dd:'Max Drawdown',sharpe:'Sharpe',calmar:'Calmar'};
  const valFmt = (k:string,x:any)=> k==='nav'?fmt(x,2):(['draw','cumulative','cagr','vol','dd'].includes(k)?pct(x):fmt(x,2));

  return <div className="his-root">
    <style>{`.his-root{--bg:#061620;--panel:#0a2230;--panel2:#0d2b3b;--line:#1d4658;--text:#dceff4;--muted:#8fb0bf;--teal:#3ddad7;--navy:#102f43;--orange:#ff8a3d;font-family:Inter,ui-sans-serif,system-ui,sans-serif;color:var(--text);background:var(--bg);border:1px solid var(--line);border-radius:14px;padding:14px;font-size:13px}.his-head{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between;margin-bottom:10px}.his-title{font-weight:700;letter-spacing:.02em;color:#fff}.his-warn{flex-basis:100%;border:1px solid rgba(255,138,61,.45);background:rgba(255,138,61,.09);color:#ffd1b0;padding:8px 10px;border-radius:10px;font-size:12px;line-height:1.35}.his-tabs,.his-wins{display:flex;gap:6px;flex-wrap:wrap}.his-btn{border:1px solid var(--line);background:var(--navy);color:var(--muted);border-radius:9px;padding:6px 10px;min-height:32px;font-weight:600;cursor:pointer}.his-btn[aria-pressed=true]{background:linear-gradient(180deg,#123f51,#0d3141);color:#fff;border-color:var(--teal)}.his-btn:disabled{opacity:.38;cursor:not-allowed}.his-legend{display:flex;gap:14px;flex-wrap:wrap;margin:6px 0 10px}.his-lg{display:inline-flex;align-items:center;gap:6px;color:var(--muted);font-weight:600}.his-dot{width:10px;height:10px;border-radius:50%}.his-card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:10px;margin-top:10px}.his-card h3{margin:0 0 8px;font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:var(--teal)}.his-chart{height:280px;width:100%}.his-tablewrap{overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid var(--line);border-radius:10px}table.his-table{border-collapse:collapse;width:100%;min-width:640px;background:var(--panel2)}.his-table th,.his-table td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}.his-table th:first-child,.his-table td:first-child{text-align:left;position:sticky;left:0;background:var(--panel2);z-index:1}.his-table th{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.04em}.his-table td{color:var(--text)}.his-sub{color:var(--muted);font-size:12px;margin:6px 0}.his-trades{display:grid;gap:8px;max-height:260px;overflow:auto;padding-right:4px}.his-trade{border:1px solid var(--line);border-radius:10px;padding:8px;background:var(--panel2)}.his-trade b{color:var(--orange)}.his-weights{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}.his-chip{border:1px solid var(--line);border-radius:999px;padding:3px 7px;color:var(--muted);background:var(--navy)}@media(max-width:640px){.his-root{padding:10px;border-radius:10px}.his-chart{height:235px}.his-btn{padding:5px 8px;font-size:12px}}`}</style>
    <div className="his-head">
      <div className="his-title">Research Terminal · Historical Analysis</div>
      <div className="his-tabs" role="group" aria-label="Simulation mode">
        <button className="his-btn" aria-pressed={mode==='simulation'} onClick={()=>{setMode('simulation');if(!h.simulation?.[win])setWin('Max')}}>Current Allocation Historical Simulation</button>
        <button className="his-btn" aria-pressed={mode==='walk'} onClick={()=>{setMode('walk');if(!h.walk?.[win])setWin('Max')}}>Walk-forward</button>
      </div>
      <div className="his-warn" role="alert">{z.meta?.comparison || h.error || 'Comparison warning unavailable.'}</div>
    </div>
    <div className="his-wins" aria-label="Window">
      {WINS.map(k=>{const ok=avail(k);return <button key={k} className="his-btn" disabled={!ok} title={ok?k:'Unavailable'} aria-pressed={win===k} onClick={()=>ok&&setWin(k)}>{k}</button>})}
    </div>
    <p className="his-sub">{mode==='walk'?'Prior 36 months only. Weights recomputed monthly.':'Today’s allocation applied retrospectively. In-sample.'} Disabled periods have insufficient history. Monthly closes only. {z.meta.rateSource} reference.</p>
    {h.error && mode==='walk' && <div className="his-warn" role="alert">{h.error}</div>}
    {!w ? <div className="his-card">No data for selected window.</div> : <>
      <div className="his-legend" aria-label="Legends">{labels.map((l,i)=><span key={l} className="his-lg"><span className="his-dot" style={{background:COL[i]}}/>{l}{!rows[i]?' · unavailable':''}</span>)}</div>
      <div className="his-card"><h3>Indexed NAV · Base 100 · {w.dates[0]} → {w.dates[w.dates.length-1]}</h3><div className="his-chart"><Chart option={{tooltip:tip,legend:{show:false},grid,xAxis:axis,yAxis:val(),series:[line(0),line(1),line(2)].filter(s=>rows[labels.findIndex(x=>x===s.name)]!==null)}} opts={{renderer:'svg'}} notMerge style={{height:'100%'}}/></div></div>
      <div className="his-card"><h3>Month-end Drawdown (%)</h3><div className="his-chart"><Chart option={{tooltip:tip,legend:{show:false},grid,xAxis:axis,yAxis:val('%'),series:[draw(0),draw(1),draw(2)].filter(s=>rows[labels.findIndex(x=>x===s.name)]!==null)}} opts={{renderer:'svg'}} notMerge style={{height:'100%'}}/></div></div>
      <div className="his-card"><h3>Performance Metrics</h3><p className="his-sub">Zero cost · Monthly rebalance · Currency: {z.meta?.currency || '—'} · Missing values shown as dash</p><div className="his-tablewrap"><table className="his-table"><thead><tr><th>Metric</th>{labels.map(l=><th key={l}>{l}</th>)}</tr></thead><tbody>{metrics.map(k=><tr key={k}><td>{mname[k]}</td>{rows.map((s:any)=><td key={k+(s?labels[rows.indexOf(s)]:'x')}>{s?valFmt(k,k==='nav'?s.nav.at(-1):s[k]):'—'}</td>)}</tr>)}</tbody></table></div></div>
      {mode==='walk'&&<details className="his-card"><summary>Monthly trades &amp; turnover</summary><p className="his-sub">Walk-forward rule: prior 36 months only · initial entry 100%</p><div className="his-trades">{(h.trades||[]).length===0 ? <div className="his-sub">No trades.</div> : h.trades.filter((t:any)=>t.date>=w.dates[0]).map((t:any,i:number)=><div key={i} className="his-trade"><b>{t.date}</b><span className="his-sub"> · Turnover {pct(t.turnover)}</span><div className="his-weights">{Object.entries(t.weights||{}).map(([k,v]:any)=><span key={k} className="his-chip">{names[k]||k}: {pct(v)}</span>)}</div></div>)}</div></details>}
    </>}
  </div>;
}
