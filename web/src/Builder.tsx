import {shared} from './publicMode'
import {PolicyFields} from './PolicyFields';
import React, { useMemo, useState } from 'react';
import { AlertTriangle, Check, ChevronDown, ChevronUp, Loader2, Lock, Sparkles } from 'lucide-react';
import ReactECharts from './ResponsiveChart';

const CLASSES = ['Equity','Government','Credit','Gold','Commodities','REITs','Cash'];
const REGIONS = [
  ['US','United States'],['CN','China'],['GB','United Kingdom'],['EU','Europe ex UK'],
  ['JP','Japan'],['DM','Other developed'],['EM','Emerging ex China']
];
const IDS = ['US','CN','GB','EU','JP','DM','EM','UST','GOV','IG','GOLD','CMD','REIT','CASH'];
const NAMES = REGIONS.map(x=>x[1]).concat(['US Treasuries','Non-US Government','Global Investment Grade','Gold','Broad Commodities','Global REITs','Local Cash']);
const RISKS = ['Conservative','Moderate','Aggressive'];

type P = { horizon:number; method:string; estimator:string; country:'US'|'CN'|'GB'; capital:number; target:number; risk:string; classes:string[]; exclude:string[]; mode:'demo'|'market'; ai:boolean };
type Props = { p:P; setP:(q:P)=>void; go:(s:string)=>void; preview:any; error:string; busy:boolean; registry:any[] };

export function Builder({p,setP,go,preview,error,busy,registry}:Props){
  const [open,setOpen]=useState(false);
  const z = preview || null;
  const weights:number[] = z?.result?.weights || Array(14).fill(0);
  const estimate = z?.result?.ret ?? null;
  const valid = p.capital>=.01 && p.capital<=1e10 && Math.abs(p.capital*100-Math.round(p.capital*100))<=1e-6 && p.target>=0 && p.target<=1 && p.classes.length>0;
  const toggle=(a:string[],v:string)=>a.includes(v)?a.filter(x=>x!==v):a.concat(v);
  const pct=(x:number)=>`${(x*100).toFixed(1)}%`;
  const money=(x:number)=>new Intl.NumberFormat('en-US',{style:'currency',currency:z?.meta?.currency||'USD',maximumFractionDigits:0}).format(x||0);
  const chart = useMemo(()=>({
    tooltip:{confine:true,trigger:'item',valueFormatter:(v:any)=>(Number(v)*100).toFixed(1)+'%'},
    legend:{show:false},
    series:[{type:'pie',radius:['48%','72%'],center:['50%','50%'],avoidLabelOverlap:true,
      label:{show:false},data:weights.map((w,i)=>({name:z?.meta?.names?.[i]||NAMES[i],value:w})).filter(d=>d.value>0.001)}],
    color:['#007e73','#102d3c','#3b8f87','#7ab5af','#b94a33','#d48977','#8aa4ad','#5d7782','#2f5f69','#9c6b5f','#c7a27b','#6f8f72','#476a86','#9aa7ad']
  }),[weights]);
  const frontier=z?.frontier||[];
  const line=useMemo(()=>({
    grid:{left:56,right:24,top:18,bottom:46},
    tooltip:{confine:true,formatter:(e:any)=>`Return ${pct(e.data[1])}<br/>Vol ${pct(e.data[0])}`},
    xAxis:{type:'value',splitNumber:3,axisLabel:{hideOverlap:true,formatter:(v:number)=>Number((v*100).toFixed(2))+'%',fontSize:10},name:'Volatility',nameLocation:'middle',nameGap:24},
    yAxis:{type:'value',axisLabel:{formatter:(v:number)=>Number((v*100).toFixed(2))+'%',fontSize:10},name:'Return',nameLocation:'middle',nameGap:34},
    series:[{type:'line',smooth:false,symbol:'none',data:frontier.map(f=>[f.vol,f.ret]),lineStyle:{color:'#007e73'},areaStyle:{color:'rgba(0,126,115,.08)'}},
      {type:'scatter',symbolSize:12,data:z?.result?[[z.result.vol,z.result.ret]]:[],itemStyle:{color:'#b94a33'}}]
  }),[frontier,z]);

  return <div className="bd-wrap">
    <style>{`
    .bd-wrap{--ink:#102d3c;--teal:#007e73;--ice:#f2f6f7;--coral:#b94a33;max-width:1280px;margin:0 auto;color:var(--ink);font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;font-variant-numeric:tabular-nums}
    .bd-head{padding:26px 0 18px;border-bottom:1px solid #d9e2e4}.bd-head h1{margin:0 0 6px;font-size:26px;letter-spacing:-.02em}.bd-head p{margin:0;color:#58707a}
    .bd-layout{display:grid;grid-template-columns:minmax(0,1.08fr) minmax(320px,.92fr);gap:18px;align-items:start;margin:18px 0}
    .bd-preview{position:sticky;top:14px}.bd-section-title{display:flex;justify-content:space-between;gap:10px;align-items:center;margin:0 0 14px;font-size:15px;font-weight:700}
    .bd-riskgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.bd-risk{border:1px solid #d5e0e2;background:#fff;border-radius:8px;padding:14px;text-align:left;cursor:pointer;color:inherit}
    .bd-risk[aria-pressed=true]{border-color:var(--teal);box-shadow:inset 0 0 0 1px var(--teal);background:#f4fbfa}.bd-risk b{display:block;margin-bottom:4px}.bd-risk small{color:#607780}
    .bd-classgrid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}.bd-check{display:flex;gap:9px;align-items:center;border:1px solid #dce5e7;border-radius:8px;padding:10px;background:white;cursor:pointer}.bd-check input{accent-color:var(--teal)}
    .bd-exhead{width:100%;display:flex;justify-content:space-between;align-items:center;border:0;background:var(--ice);border-radius:8px;padding:11px 12px;color:var(--ink);font-weight:650;cursor:pointer}.bd-exbody{padding:12px 2px;display:grid;grid-template-columns:repeat(2,1fr);gap:8px}
    .bd-kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0}.bd-kpi{background:var(--ice);border-radius:8px;padding:10px}.bd-kpi b{display:block;font-size:16px}.bd-kpi span{font-size:11px;color:#637982}
    .bd-bar{display:grid;grid-template-columns:96px 1fr 54px;gap:8px;align-items:center;margin:7px 0;font-size:12px}.bd-track{height:7px;background:#e7eef0;border-radius:99px;overflow:hidden}.bd-fill{height:100%;background:var(--teal);border-radius:99px}.bd-alloc{max-height:260px;overflow:auto;padding-right:4px}
    .bd-targetok{color:var(--teal);font-weight:700}.bd-targetbad{color:var(--coral);font-weight:700}.bd-disabled{opacity:.55}.bd-foot{font-size:12px;color:#647982;border-top:1px solid #dce4e6;padding-top:12px;margin-top:14px}
    @media(max-width:900px){.bd-layout{grid-template-columns:1fr}.bd-preview{position:static}.bd-riskgrid,.bd-kpis{grid-template-columns:1fr}.bd-classgrid,.bd-exbody{grid-template-columns:1fr}.bd-head h1{font-size:22px}}
    `}</style>
    <header className="bd-head">
      <h1>Institutional Portfolio Builder</h1>
      <p>Strategic and goal-aware allocation · reporting currency basis · distribution channels are not independently verified.</p>
    </header>

    <div className="bd-layout">
      <main>
        <section className="panel" style={{marginBottom:18}}>
          <h2 className="bd-section-title">Profile</h2>
          <div className="grid2">
            <label className="label">Base country / reporting currency
              <select className="bd-input" value={p.country} onChange={e=>setP({...p,country:e.target.value as P['country']})}>
                <option value="US">United States — USD</option><option value="CN">China — CNY</option><option value="GB">United Kingdom — GBP</option>
              </select>
            </label>
            <label className="label">Data channel
              <div className="row" role="radiogroup">
                <button type="button" className={p.mode==='demo'?'btn':'secondary'} aria-pressed={p.mode==='demo'} onClick={()=>setP({...p,mode:'demo',ai:p.ai})}><Sparkles size={14}/> Demo</button>
                <button hidden={shared} disabled={shared} style={shared?{display:"none"}:{}} type="button" className={p.mode==='market'?'btn':'secondary'} aria-pressed={p.mode==='market'} onClick={()=>setP({...p,mode:'market',ai:false})}><Lock size={14}/> iFinD / import</button>
              </div>
            </label>
            <label className="label">Principal amount
              <input className="bd-input" type="number" min={0.01} max={1e10} step={0.01} value={p.capital} onChange={e=>setP({...p,capital:Number(e.target.value)})}/>
            </label>
            <label className="label">Target annual return (%)
              <input className="bd-input" type="number" min={0} max={100} step={0.01} value={+(p.target*100).toFixed(2)} onChange={e=>setP({...p,target:Number(e.target.value)/100})}/>
            </label>
          </div>
          <label hidden={shared} className={'bd-check '+(p.mode!=='demo'?'bd-disabled':'')} style={{marginTop:12,display:shared?"none":undefined}}>
            <input type="checkbox" checked={p.ai && p.mode==='demo'} disabled={p.mode!=='demo'} onChange={e=>setP({...p,ai:e.target.checked})}/>
            <span><b>Optional DeepSeek research</b><br/><small className="muted">Synthetic only. Sends study metrics and profile tier to Ark. Calls and retries can incur charges.</small></span>
          </label>
        </section>

        <section className="panel" style={{marginBottom:18}}>
          <PolicyFields p={p} setP={setP}/><h2 className="bd-section-title">Risk policy <span className="muted" style={{fontWeight:500}}>choose one</span></h2>
          <div className="bd-riskgrid" role="radiogroup">
            {RISKS.map(r=><button key={r} type="button" className="bd-risk" aria-pressed={p.risk===r} onClick={()=>setP({...p,risk:r})}>
              <b>{r}</b><small>{r==='Conservative'?'Capital stability and lower drawdown':r==='Moderate'?'Balanced return and drawdown budget':'Higher equity and volatility budget'}</small>
            </button>)}
          </div>
        </section>

        <section className="panel" style={{marginBottom:18}}>
          <h2 className="bd-section-title">Asset-class limits</h2>
          <div className="bd-classgrid">
            {CLASSES.map(c=><label key={c} className="bd-check"><input type="checkbox" checked={p.classes.includes(c)} onChange={()=>setP({...p,classes:toggle(p.classes,c)})}/><span>{{Government:'Government bonds',Credit:'Corporate bonds'}[c]||c}{c==='Commodities'&&<small className="muted"> · off by default</small>}</span></label>)}
          </div>
          <button type="button" className="bd-exhead" style={{marginTop:14}} aria-expanded={open} onClick={()=>setOpen(!open)}>
            Advanced · included equity markets {open?<ChevronUp size={17}/>:<ChevronDown size={17}/>}
          </button>
          {open && <div className="bd-exbody">
            {registry.filter(x=>x.assetClass==="Equity").map(({id,name:n})=><label key={id} className="bd-check"><input type="checkbox" checked={!p.exclude.includes(id)} onChange={()=>setP({...p,exclude:toggle(p.exclude,id)})}/><span>{n} <small className="muted">({id})</small></span></label>)}
          </div>}
        </section>
        {error && <div className="error" role="alert"><AlertTriangle size={16}/>{error}</div>}
      </main>

      <aside className="panel bd-preview" aria-live="polite">
        <h2 className="bd-section-title">Calculated preview {busy&&<Loader2 className="muted" size={16}/>}</h2>
        {!z ? <div className="notice">Enter a valid profile to generate a constrained preview.</div> : <>
          <div className="bd-kpis">
            <div className="bd-kpi"><span>Estimate</span><b className={estimate!=null&&Math.abs(estimate-p.target)<=.01?'bd-targetok':'bd-targetbad'}>{pct(estimate||0)}</b></div>
            <div className="bd-kpi"><span>Target</span><b>{pct(p.target)}</b></div>
            <div className="bd-kpi"><span>Vol / Max DD</span><b>{pct(z.result.vol)}</b><span>{pct(z.result.dd)}</span></div>
          </div>
          <ReactECharts option={chart} style={{height:245}} opts={{renderer:'svg'}}/>
          <div className="bd-alloc">
            {weights.map((w,i)=>w>.001&&<div className="bd-bar" key={IDS[i]}><span>{z.meta.names[i]||NAMES[i]}</span><div className="bd-track"><div className="bd-fill" style={{width:`${Math.min(100,w*100)}%`}}/></div><b>{pct(w)}</b></div>)}
          </div>
          <div className="row" style={{justifyContent:'space-between',marginTop:10}}><span className="muted">Invested amount</span><b>{money(p.capital)}</b></div>
          {frontier.length>1 && <ReactECharts option={line} style={{height:210,marginTop:8}} opts={{renderer:'svg'}}/>}
          {z.warnings?.map((w:string,i:number)=><div className="notice" key={i}><AlertTriangle size={15}/>{w}</div>)}
          <button type="button" className="btn" style={{width:'100%',marginTop:12}} disabled={!valid||busy} onClick={()=>valid&&go('Workspace')}>
            {busy?<Loader2 size={16}/>:<Check size={16}/>} Review run in Workspace
          </button>
          <p className="bd-foot">Base is reporting only. Market imports require a verified approved local source; estimates are not guarantees.</p>
        </>}
      </aside>
    </div>
  </div>;
}
