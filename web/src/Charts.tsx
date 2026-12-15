import {History} from './History';
import {SafeTable} from './SafeTable';
import React, {useMemo, useState} from 'react';
import ReactECharts from './ResponsiveChart';
import {AlertTriangle, ArrowDownRight, ArrowUpRight, CheckCircle2, Info, Target} from 'lucide-react';

type M=ReturnType<typeof getM>;
const IDS=['US','CN','GB','EU','JP','DM','EM','UST','GOV','IG','GOLD','CMD','REIT','CASH'];
const REG=['United States','China','United Kingdom','Europe ex-UK','Japan','Other developed','Emerging ex-China'];
const ROLE=['Equity','Equity','Equity','Equity','Equity','Equity','Equity','Government','Government','Credit','Gold','Commodities','REITs','Cash'];
const COLORS=['#007e73','#2a9d8f','#457b9d','#6d597a','#b56576','#e07a5f','#c9a227','#1f6f8b','#76a6c6','#8ab17d','#c8963e','#9c6644','#a478a8','#6b7f8c'];
const getM=(z:any)=>(z?.result??z?.metrics??{}) as any;
const pct=(x:number,d=1)=>`${(100*x).toFixed(d)}%`;
const money=(x:number,c='USD')=>new Intl.NumberFormat('en-US',{style:'currency',currency:c,maximumFractionDigits:2}).format(x||0);
const num=(x:number,d=2)=>Number.isFinite(x)?x.toFixed(d):'—';
const sum=(a:number[])=>a.reduce((x,y)=>x+(y||0),0);
const palette=['#007e73','#457b9d','#b94a33','#c9a227','#6d597a','#8ab17d','#6b7f8c'];

export function Charts({z,tab}:{z:any;tab:'Summary'|'Analytics'|'Compare'|'Stress'}){
 const m:M=getM(z), meta=z?.meta??{}, cur=meta.currency||'USD';
 const [sort,setSort]=useState<'id'|'w'|'amt'>('w');
 const [sc,setSc]=useState(0);
 const [shocks,setShocks]=useState<number[]>([]);
 const ids:string[]=meta.ids||IDS, names:string[]=meta.names||ids;
 const w:number[]=m.weights||ids.map(()=>0), amt:number[]=m.amounts||ids.map(()=>0);
 const active=ids.map((id,i)=>({id,name:names[i]||id,role:meta.registry?.[i]?.assetClass||ROLE[i]||'',w:w[i]||0,a:amt[i]||0,rc:m.rc?.[i]||0})).filter(x=>Math.abs(x.w)>1e-6);
 const scen=z.scenarios||[], sh=shocks.length?shocks:(scen[sc]?.shock||ids.map(()=>0));
 const contrib=ids.map((_,i)=>(sh[i]||0)*(w[i]||0));
 const total=sum(contrib), curLoss=sum(contrib.slice(0,7));
 const growth=(nav:number[])=>nav.map(v=>(v/nav[0]-1)*100);
 const bench=z.benchmark, peers=z.peers||[], ref=z.unrestricted;
 const grid={left:40,right:20,top:54,bottom:52};
 const base={color:palette,textStyle:{fontFamily:'system-ui, sans-serif'},tooltip:{confine:true,trigger:'axis',valueFormatter:(v:any)=>`${Number(v).toFixed(2)}%`},grid};
 const chartOpts={renderer:'svg'};
 const heat=useMemo(()=>{const c=z.corr||[];return {tooltip:{trigger:"item",formatter:(p:any)=>ids[p.value[1]]+" × "+ids[p.value[0]]+": "+p.value[2]},grid:{left:42,right:10,top:16,bottom:87},xAxis:{type:'category',data:ids,axisLabel:{rotate:90,interval:0,fontSize:10}},yAxis:{type:'category',data:ids,axisLabel:{fontSize:10}},visualMap:{min:-1,max:1,calculable:false,text:['+1','-1'],itemWidth:10,itemHeight:112,orient:'horizontal',left:'center',bottom:0,inRange:{color:['#b94a33','#f2f6f7','#007e73']}},series:[{type:'heatmap',data:c.flatMap((r:number[],i:number)=>r.flatMap((v,j:number)=>v==null?[]:[[j,i,+v.toFixed(3)]])),label:{show:ids.length<=10,fontSize:9},emphasis:{itemStyle:{shadowBlur:8}}}]}},[z,ids]);

const Donut=()=>{
  const total=sum(amt);
  const data=active.map(d=>({name:d.name,value:+(d.w*100).toFixed(3),itemStyle:{color:COLORS[ids.indexOf(d.id)]}}));
  const option={
    aria:{enabled:true},
    tooltip:{
      trigger:'item',
      confine:true,
      renderMode:'richText',
      valueFormatter:(v:number)=>`${Number(v).toFixed(3)}%`,

    },
    legend:{show:false},
    series:[
      {
        type:'pie',
        radius:['58%','78%'],
        center:['50%','50%'],
        avoidLabelOverlap:true,
        label:{show:false},
        labelLine:{show:false},
        itemStyle:{borderColor:'#fff',borderWidth:3,borderRadius:6},
        emphasis:{scale:true,scaleSize:4},
        data
      }
    ]
  };
  return (
    <div className="allocation-chart" role="img" aria-label={`Allocation donut chart. Total ${new Intl.NumberFormat('en-US',{style:'currency',currency:cur}).format(total)}.`}>
      <div className="allocation-head">
        <div className="muted">Total allocation · {cur}</div>
        <div className="allocation-value">
          {money(total,cur)}
        </div>
      </div>
      <ReactECharts
        option={option}
        style={{width:'100%',height:252,minWidth:0}}
        notMerge
        opts={chartOpts as any}
      />
    </div>
  );
};
 const rows=[...active].sort((a,b)=>sort==='id'?a.id.localeCompare(b.id):sort==='amt'?b.a-a.a:b.w-a.w);
 const outlook=m.outlook||[0,0,0], feasible=z.maxReturn!=null && z.p?.target<=z.maxReturn;

 return <div className="ch-wrap">
  <style>{`
.ch-wrap{color:#102d3c;font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}.ch-grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px}.ch-card{background:#fff;border:1px solid #d9e2e5;border-radius:8px;padding:18px}.ch-title{font:700 15px system-ui;margin:0 0 12px;display:flex;gap:8px;align-items:center}.ch-sub{font-size:12px;color:#667882;margin:-6px 0 12px}.ch-table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:12px}.ch-table th{text-align:left;color:#667882;font-weight:600;padding:8px 9px;border-bottom:1px solid #d9e2e5;cursor:default;white-space:nowrap}.ch-table td{padding:8px 9px;border-bottom:1px solid #edf1f2;white-space:nowrap}.ch-table tr:last-child td{border-bottom:0}.ch-dot{width:9px;height:9px;border-radius:50%;display:inline-block;margin-right:7px}.ch-swatch{display:inline-flex;align-items:center}.ch-kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:12px}.ch-kpi{background:#f2f6f7;border-radius:8px;padding:11px}.ch-kpi b{display:block;font-size:17px;font-variant-numeric:tabular-nums}.ch-kpi span{font-size:11px;color:#667882}.ch-legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;margin:4px 0 8px}.ch-tag{display:inline-flex;align-items:center;gap:5px}.ch-shockgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}.ch-field{display:flex;flex-direction:column;gap:4px}.ch-field label{font-size:11px;color:#667882}.ch-field input{width:100%;box-sizing:border-box;border:1px solid #cbd6d9;border-radius:8px;padding:8px;font:14px system-ui;font-variant-numeric:tabular-nums}.ch-field input:focus{outline:2px solid rgba(0,126,115,.22);border-color:#007e73}.ch-loss{font-size:24px;font-weight:750;font-variant-numeric:tabular-nums}.ch-neg{color:#b94a33}.ch-pos{color:#007e73}.ch-note{display:flex;gap:8px;align-items:flex-start;background:#f2f6f7;border:1px solid #dce4e7;border-radius:8px;padding:10px;font-size:12px;color:#40535d}.ch-warn{display:flex;gap:8px;align-items:flex-start;background:#fbf0ec;border:1px solid #e4bcb0;border-radius:8px;padding:10px;font-size:12px;color:#733527}.ch-stack{display:grid;gap:18px}.ch-small{font-size:11px;color:#667882}.ch-role{color:#667882;font-size:11px}@media(max-width:800px){.ch-grid2{grid-template-columns:1fr}.ch-card{padding:14px}.ch-shockgrid{grid-template-columns:1fr 1fr}}@media(max-width:480px){.ch-kpis{grid-template-columns:1fr}.ch-shockgrid{grid-template-columns:1fr}.ch-table{font-size:11px}}
`}</style>
  {z.warnings?.length>0 && <div className="ch-stack" style={{marginBottom:18}}>{z.warnings.map((x:string,i:number)=><div className="ch-warn" key={i}><AlertTriangle size={15}/><span>{x}</span></div>)}</div>}

  {tab==='Summary' && <div className="ch-grid2">
   <div className="ch-card"><h3 className="ch-title">Allocation</h3><Donut/></div>
   <div className="ch-card"><h3 className="ch-title">Holdings, amounts and roles</h3><SafeTable><table className="ch-table">
    <thead><tr><th onClick={()=>setSort('id')}>Holding</th><th>Role</th><th onClick={()=>setSort('w')}>Weight</th><th onClick={()=>setSort('amt')}>Amount</th></tr></thead>
    <tbody>{rows.map(d=><tr key={d.id}><td><span className="ch-swatch"><i className="ch-dot" style={{background:COLORS[ids.indexOf(d.id)]}}/>{d.name}</span></td><td className="ch-role">{d.role}</td><td>{pct(d.w,2)}</td><td>{money(d.a,cur)}</td></tr>)}</tbody>
   </table></SafeTable>
   <p className="muted">Rolling one-year scenarios · historical sample</p><div className="ch-kpis"><div className="ch-kpi"><span>Bear / 10th</span><b>{pct(outlook[0],1)}</b></div><div className="ch-kpi"><span>Median</span><b>{pct(outlook[1],1)}</b></div><div className="ch-kpi"><span>Bull / 90th</span><b>{pct(outlook[2],1)}</b></div></div></div>
   <div className="ch-card"><h3 className="ch-title"><Target size={16}/>Target feasibility</h3><p className="ch-sub">Annual target {pct(z.p?.target??0,1)}; constrained maximum estimated return {pct(z.maxReturn||0,1)}.</p>
    <div className={feasible?'ch-note':'ch-warn'}>{feasible?<CheckCircle2 size={16}/>:<AlertTriangle size={16}/> }<span>{feasible?'Target is within the estimated model range. Outcomes remain uncertain.':'The target exceeds the constrained maximum; review the assumptions and target.'}</span></div>
    <p className="ch-small" style={{marginTop:12}}>Overlapping 12-month sample percentiles, not future probabilities.</p></div>
   <div className="ch-card"><h3 className="ch-title">Concentration</h3><div className="ch-kpis"><div className="ch-kpi"><span>HHI</span><b>{num(m.hhi||0,3)}</b></div><div className="ch-kpi"><span>Effective names</span><b>{num(1/m.hhi,1)}</b></div><div className="ch-kpi"><span>Nonzero holdings</span><b>{active.length}</b></div></div><p className="ch-small" style={{marginTop:12}}>Effective names = 1 / HHI. Diversification ratio = {num(m.dr,2)} (weighted standalone volatility divided by portfolio volatility).</p></div>
  </div>}

  {tab==='Analytics' && <div className="ch-stack">
   {z.history?<History z={z}/>:(<div className="ch-grid2"><div className="ch-card"><h3 className="ch-title">Indexed growth</h3><ReactECharts opts={chartOpts as any} notMerge style={{height:290}} option={{...base,legend:{top:0,type:'scroll',itemWidth:14,textStyle:{fontSize:11}},xAxis:{type:'category',axisLabel:{hideOverlap:true,formatter:(x:string)=>x.slice(0,7)},data:['Start',...meta.dates]},yAxis:{type:'value',name:'%'},series:[{name:'Portfolio',type:'line',smooth:false,showSymbol:false,data:growth(m.nav||[1])},{name:'60/40 benchmark',type:'line',smooth:false,showSymbol:false,data:growth(bench?.nav||[1]),lineStyle:{type:'dashed'}}]}}/></div>
   <div className="ch-card"><h3 className="ch-title">Underwater drawdown</h3><ReactECharts opts={chartOpts as any} notMerge style={{height:290}} option={{...base,tooltip:{confine:true,trigger:'axis',valueFormatter:(v:any)=>`${Number(v).toFixed(2)}%`},xAxis:{type:'category',axisLabel:{hideOverlap:true,formatter:(x:string)=>x.slice(0,7)},data:['Start',...meta.dates]},yAxis:{type:'value',max:0},series:[{name:'Drawdown',type:'line',areaStyle:{color:'rgba(185,74,51,.18)'},lineStyle:{color:'#b94a33'},showSymbol:false,data:(m.draw||[]).map(x=>x*100)}]}}/></div></div>)}
   <div className="ch-grid2"><div className="ch-card"><h3 className="ch-title">Risk frontier and portfolio</h3><ReactECharts opts={chartOpts as any} notMerge style={{height:300}} option={{...base,tooltip:{confine:true,formatter:(p:any)=>`${p.seriesName}<br/>Vol ${pct(p.value[0]/100,1)}<br/>Return ${pct(p.value[1]/100,1)}`},xAxis:{type:'value',splitNumber:4,axisLabel:{hideOverlap:true},name:'Volatility %',nameLocation:'middle',nameGap:24},yAxis:{type:'value',name:'Return %'},series:[{name:'Efficient frontier',type:'line',showSymbol:false,data:(z.frontier||[]).map(f=>[f.vol*100,f.ret*100]),lineStyle:{color:'#457b9d'}},{name:'Portfolio',type:'scatter',symbolSize:14,itemStyle:{color:'#b94a33'},data:[[m.vol*100,m.ret*100]]}]}}/></div>
   <div className="ch-card"><h3 className="ch-title">Capital versus signed risk share</h3><ReactECharts opts={chartOpts as any} notMerge style={{height:300}} option={{...base,legend:{top:0,type:'scroll',itemWidth:14,textStyle:{fontSize:11}},xAxis:{type:'category',data:active.map(d=>d.id),axisLabel:{rotate:90,interval:0,fontSize:10}},yAxis:{type:'value',name:'%'},series:[{name:'Capital weight',type:'bar',data:active.map(d=>+(d.w*100).toFixed(2))},{name:'Risk contribution',type:'bar',data:active.map(d=>+((d.rc||0)*100).toFixed(2))}]}}/></div></div>
   <div className="ch-grid2"><div className="ch-card"><h3 className="ch-title">Correlation matrix</h3><ReactECharts opts={chartOpts as any} notMerge style={{height:390}} option={heat}/></div>
   <div className="ch-card"><h3 className="ch-title">Equity regions and currency exposure</h3><SafeTable><table className="ch-table"><thead><tr><th>Region</th><th>Equity weight</th><th>Currency knowledge</th></tr></thead><tbody>{REG.map((r,i)=><tr key={ids[i]}><td>{names[i]}</td><td>{pct(w[i]||0,2)}</td><td>{'Look-through unavailable'}</td></tr>)}</tbody></table></SafeTable>
    <div className="ch-warn" style={{marginTop:12}}><Info size={15}/><span>Regional weights are known, but constituent currency hedging is not supplied. Treat non-base currency effects as an unknown additional risk.</span></div></div></div>
   <div className="ch-note"><AlertTriangle size={15}/><span>In-sample warning: correlations, frontier, Sharpe and drawdown statistics rely on the same historical or deterministic demo sample used for construction; future regimes may differ. Walk-forward results are reported separately.</span></div>
  </div>}

  {tab==='Compare' && <div className="ch-stack"><div className="ch-card"><h3 className="ch-title">Peer, benchmark and unrestricted comparison</h3>
   <div className="ch-legend"><span className="ch-tag"><i className="ch-dot" style={{background:'#007e73'}}/>Portfolio</span><span className="ch-tag"><i className="ch-dot" style={{background:'#457b9d'}}/>Peers / benchmark</span><span className="ch-tag"><i className="ch-dot" style={{background:'#b94a33'}}/>Unrestricted reference</span></div>
   <ReactECharts opts={chartOpts as any} notMerge style={{height:340}} option={{...base,legend:{top:0,type:'scroll'},xAxis:{type:'category',axisLabel:{interval:0,fontSize:10,rotate:32},data:['Return','Volatility','Drawdown','CAGR']},yAxis:{type:'value',axisLabel:{formatter:'{value}%'}},series:[m,...peers.filter(x=>x.name!==m.name),bench,ref].filter(Boolean).map((x,i)=>({name:x.name||`Series ${i}`,type:'bar',data:[x.ret*100,x.vol*100,x.dd*100,x.cagr*100],itemStyle:{color:i===0?'#007e73':x===ref?'#b94a33':'#457b9d'}}))}}/>
   <SafeTable><table className="ch-table"><thead><tr><th>Strategy</th><th>Return</th><th>Vol</th><th>Drawdown</th><th>Sharpe</th><th>Status</th></tr></thead><tbody>
    {[m,...peers.filter(x=>x.name!==m.name),bench,ref].filter(Boolean).map((x,i)=><tr key={i}><td>{x.name||'Portfolio'}</td><td>{pct(x.ret,1)}</td><td>{pct(x.vol,1)}</td><td className="ch-neg">{pct(x.dd,1)}</td><td>{x.sharpe==null?'—':num(x.sharpe,2)}</td><td>{x===ref?'Reference':x===bench?'Benchmark':x===m?'Selected':'Peer'}</td></tr>)}
   </tbody></table></SafeTable></div>
   {!ref && <div className="ch-warn"><AlertTriangle size={15}/><span>An unrestricted reference is omitted because no feasible unrestricted solution was returned under the available data.</span></div>}
   <div className="ch-note"><Info size={15}/><span>Full universe restores excluded sleeves under your risk policy. The 60/40 benchmark is independent of your restrictions. Neither is a recommendation.</span></div></div>}

  {tab==='Stress' && <div className="ch-grid2"><div className="ch-card"><h3 className="ch-title">Scenario assumptions</h3>
   <div className="row" style={{marginBottom:14}}>{scen.map((s:any,i:number)=><button key={s.name} className={`btn ${i===sc&&!shocks.length?'':'secondary'}`} onClick={()=>{setSc(i);setShocks([])}}>{s.name}</button>)}</div>
   <p className="ch-sub">Edit simple percentage shocks; contribution equals shock × current weight.</p>
   <div className="ch-shockgrid">{ids.map((id,i)=><div className="ch-field" key={id}><label>{id}</label><input type="number" step="0.5" aria-label={`${id} shock percent`} min={-100} max={100} value={Number(((sh[i]||0)*100).toFixed(2))} onChange={e=>{const v=Number(e.target.value)/100;const n=[...(shocks.length?shocks:sh)];n[i]=Math.max(-1,Math.min(1,v));setShocks(n)}}/></div>)}</div>
   <button className="secondary" style={{marginTop:14}} onClick={()=>setShocks([])}>Reset selected scenario</button></div>
   <div className="ch-card"><h3 className="ch-title">Estimated portfolio impact</h3>
    <div className={`ch-loss ${total<=0?'ch-neg':'ch-pos'}`} style={{marginBottom:6}}>{total<=0?<ArrowDownRight size={22} style={{verticalAlign:'-4px'}}/>:<ArrowUpRight size={22} style={{verticalAlign:'-4px'}}/>}{pct(total,2)}</div>
    <p className="ch-sub">≈ {money(total*z.p.capital,cur)} · equity contribution {pct(curLoss,2)}</p>
    <ReactECharts opts={chartOpts as any} notMerge style={{height:360}} option={{tooltip:{confine:true,trigger:'axis',valueFormatter:(v:any)=>`${Number(v).toFixed(2)}%`},grid:{left:48,right:58,top:12,bottom:32},xAxis:{type:'value',splitNumber:3,axisLabel:{hideOverlap:true,formatter:'{value}%'}},yAxis:{type:'category',data:active.map(d=>d.id)},series:[{type:'bar',data:active.map(d=>+((sh[ids.indexOf(d.id)]||0)*d.w*100).toFixed(3)),itemStyle:{color:(p:any)=>p.value<0?'#b94a33':'#007e73'},label:{show:true,position:'right',formatter:(p:any)=>p.value===0?'':p.value.toFixed(2)+'%',color:'#17374b',fontSize:10,backgroundColor:'rgba(255,255,255,.94)',padding:1}}]}}/>
    <div className="ch-warn" style={{marginTop:12}}><AlertTriangle size={15}/><span>Static dot-product stress ignores correlations, rebalancing, liquidity and second-order losses. It is an educational sensitivity test, not a forecast.</span></div></div></div>}
 </div>
}
