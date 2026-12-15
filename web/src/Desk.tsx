import React,{useState,useEffect} from 'react'
import {Timeline} from './Timeline'
import {Attribution} from './Attribution'
import {Matrix} from './Matrix'
import {useDesk} from './useDesk'
import replay from '../../docs/evidence/gai20_runtime/replay.json'
import './desk20.css'

const pct=(n:number)=>(n*100).toFixed(2)+'%'
function save(r:any){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:'application/json'}))
 a.download='GAI-'+r.id+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
export function Desk({p,available,go}:any){
 const {run,error,busy,send,open}=useDesk()
 const [demo,setDemo]=useState(!available)
 const [list,setList]=useState<any[]>([])
 const [extra,setExtra]=useState<any>({liquidity:'',reserve:'',loss:''})
 useEffect(()=>{fetch('/api/research/runs').then(x=>x.json()).then(setList).catch(()=>setList([]))},[run?.status])
 const r:any=demo?(replay as any).id?replay:null:run
 const z=r?.result,q=z?.portfolio
 const ccy=({GB:'GBP',CN:'CNY',US:'USD'} as any)[p.country]
 const start=(e:any)=>{e.preventDefault();send('start',{...p,ai:false,liquidity:+extra.liquidity/100,reserve:+extra.reserve/100,loss:extra.loss===''?null:+extra.loss/100})}
 return <div className="deskResearch">
 <div className="drHead"><div><small>INVESTMENT COMMITTEE　 /　02</small><h1>AI Research Desk</h1></div>
 <div className="drBtns"><button className="secondary" onClick={()=>go('Build')}>Quantitative baseline</button>
 {available&&<button className="btn" onClick={()=>setDemo(!demo)}>{demo?'AI research mode':'Offline replay'}</button>}</div></div>
 {!demo?<form className="panel" onSubmit={start}>
 <h3>New mandate · {p.country} / {ccy} {p.capital.toLocaleString()}</h3>
 <p>{p.risk} · {p.horizon===10?'10+':p.horizon} years · {pct(p.target)} goal · {p.method} · {p.classes.join(' / ')} {p.exclude.length?' · Exclude '+p.exclude.join(', '):''}</p>
 <details><summary>Advanced preferences</summary><div className="drGrid">{Object.entries({liquidity:'Near-term liquidity',reserve:'Cash reserve',loss:'Maximum acceptable loss'}).map(([k,label])=><label key={k}>{label} (%)<input type="number" min="0" max="100" step=".01" placeholder="Optional" value={extra[k]} onChange={e=>setExtra({...extra,[k]:e.target.value})}/></label>)}</div>
 <p>Cash floors overlap. A loss limit screens modeled stress and past month-end drawdown only. No loss guarantee.</p></details>
 <p>DeepSeek · public evidence + {p.mode==='demo'?'synthetic risk panel':'private local market calculations'}. Sends mandate categories and public research. Paid model calls may apply.</p>
 <div className="drBtns"><button className="btn" disabled={busy||run?.status==='RUNNING'}>Start AI research</button><button type="button" className="secondary" onClick={()=>go('Build')}>Edit mandate</button>
 {list.length>0&&<select aria-label="Open study" value={run?.id||''} onChange={e=>open(e.target.value)}><option value="" disabled>Past studies</option>{list.map(x=><option key={x.id} value={x.id}>{x.created.slice(0,16)} · {x.status} · {x.id.slice(0,5)}</option>)}</select>}</div>
 </form>:<div className="panel"><b>Offline classroom replay</b><p>Archived public research and simulated portfolio. Frozen example, independent of Build. No model call.</p></div>}
 {error&&!demo&&<p role="alert">{error}</p>}
 {r&&<div className="drLayout"><aside><Timeline run={r}/>
 {!demo&&<div className="drBtns">{r.status==='RUNNING'&&<button className="secondary" disabled={busy} onClick={()=>send('cancel')}>Cancel after current call</button>}{r.status==='PAUSED'&&<button className="btn" onClick={()=>send('resume')}>Resume</button>}<button className="secondary" onClick={()=>open(r.id)}>Check status</button></div>}
 <p>{r.source} · {r.asof} · {r.private?'Memory only':'Local record'}</p>
 <details><summary>Audit · {r.calls.length} calls</summary>{r.calls.map((x:any,i:number)=><p key={i}>{x.role} · {x.model||x.status} · {x.tokens} tokens</p>)}
 {r.repairs.map((v:any)=><p key={v.findingId}>{v.owner} · {v.problem} → {v.requiredRepair}</p>)}</details></aside>
 <main><section className="panel"><small>{r.profile.country} · {r.profile.risk} · {r.profile.horizon}y · {r.profile.method} · {r.profile.mode} · {r.created.slice(0,16)} UTC</small>
 <h2>{z?'CIO investment outlook':r.status}</h2>
 {r.error&&<p role="alert">{r.error}</p>}
 {!z&&<p>{r.events.at(-1)?.message} · No approved allocation yet.</p>}
 {z&&<><p>{z.report.summary}</p><p><b>Watch</b> · {z.report.monitor}</p><p>{z.report.risks}</p>
 <p><b>Independent review · {z.risk.status}</b> {z.risk.reason}</p>
 {r.profile.mode==='market'&&<p>External review covers public research and policy only. Private numerical checks run locally.</p>}
 {!r.private&&r.profile.mode!=='market'&&<button className="secondary" onClick={()=>save(r)}>Export study JSON</button>}</>}</section>
 {q&&<>
 <section className="panel"><h2>Global outlook · {z.macro.regime}</h2><p>{z.macro.summary}</p><p>{z.macro.countries}</p>
 <details><summary>Drivers, policies &amp; alternative paths</summary>{['drivers','policy','implications','base','bull','bear','risks','limits','evidence'].map(k=><p key={k}><b>{k}</b> · {String(z.macro[k])}</p>)}<p>{z.assets.scenarios}</p></details>
 <p><b>Committee</b> · {z.committee.reason}</p></section>
 <Matrix views={z.ratings}/>
 <section className="panel"><h2>Personal allocation · {q.currency} {r.profile.capital.toLocaleString()}</h2><p>{z.strategist.rationale}</p>
 <div className="drGrid">{Object.entries({'Estimated return':q.expected,'Volatility':q.audit.vol,'Risk ceiling':q.audit.cap,'Return less goal':q.gap,'Feasible maximum':q.maximum,'Simulated drawdown':q.audit.dd}).map(([k,v]:any)=><div key={k}><small>{k}</small><h3>{pct(v)}</h3></div>)}</div>
 <p>{q.audit.goalFeasible?'Goal within estimated range.':'Target exceeds the estimated feasible maximum.'} Estimates use historical inputs. No guarantees.</p>
 <p>Simulated drawdown on capital {q.currency} {q.drawdownAmount.toFixed(2)} · Illustrative ticket {q.ticket} · Extra cash {q.residual.toFixed(2)}. Fractional holdings assumed. Actual minimums, fees and eligibility unverified.</p>
 <Attribution portfolio={q}/></section>
 <section className="panel"><h3>Evidence ledger</h3>{z.lookup.map((f:any)=><details key={f.id}><summary>{f.id} · {f.date||f.status} · {f.indicator}</summary>{f.url&&<p>{f.value} {f.unit} · previous {f.previous} on {f.previousDate} · <a href={f.url}>FRED</a> · retrieved {f.retrieved} · release date unverified</p>}</details>)}
 <p>Research expires on evidence changes or the stated review date. Baseline history excludes current AI views.</p></section></>}
 </main></div>}
 </div>
}
