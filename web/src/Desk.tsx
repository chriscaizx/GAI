import {FiveAssetAllocation} from './FiveAssetAllocation';
import React,{useState,useEffect} from 'react'
import {Timeline} from './Timeline'
import {Attribution} from './Attribution'
import {Matrix} from './Matrix'
import replay from '../../docs/evidence/gai20_runtime/replay.json'
import './desk20.css'

const pct=(n:number)=>(n*100).toFixed(2)+'%'
function save(r:any){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:'application/json'}))
 a.download='GAI-'+r.id+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
export function Desk({r,send,open,busy,versions}:any){
 const z=r.status==='VERIFIED'?r.result:null,q=z?.portfolio,demo=r.id===replay.id
 return <div className="deskResearch">
 <small>Study {r.id} · {r.methodology}</small>
 {r.repairs.length>0 && <details><summary>Review findings · {r.repairs.length}</summary>{r.repairs.map((v:any,i:number)=><p key={i}>{v.reviewStage} → {v.owner} · {v.problem} · {v.requiredRepair}</p>)}</details>}
 <h1>{z?'Investment results':'AI Research Desk'}</h1>
 {r&&<div className="drLayout"><aside><Timeline run={r}/>
 {!demo&&<div className="drBtns">{r.status==='RUNNING'&&<button className="secondary" disabled={busy} onClick={()=>send('cancel')}>Cancel after current call</button>}{r.status==='PAUSED'&&<button className="btn" onClick={()=>send('resume')}>Resume</button>}<button className="secondary" onClick={()=>open(r.id)}>Check status</button></div>}
 <p>Risk inputs · {r.source} · {r.asof} · {r.private?'Memory only':'Study record'}</p>
 <details><summary>Audit · {r.calls.length} calls</summary>{r.calls.map((x:any,i:number)=><p key={i}>{x.role} · {x.model||x.status} · {x.tokens} tokens</p>)}
 {r.repairs.map((v:any)=><p key={v.findingId}>{v.owner} · {v.problem} → {v.requiredRepair}</p>)}</details></aside>
 <main>{r.profile.mode==='market'&&versions?.[r.profile.country]!==r.snapshot&&<p className="notice">Frozen study · market version changed or unavailable. Start a fresh study before using these views.</p>}<section className="panel"><small>{r.profile.country} · {r.profile.risk} · {r.profile.horizon}y · Goal {pct(r.profile.target)} · {r.profile.method} · {r.profile.mode} · {r.created?.slice(0,16)} UTC</small>
 <h2>{z?'Executive summary':r.status}</h2>
 {r.error&&<p role="alert">{r.error}</p>}
 {r.status==='BLOCKED'&&r.stage==='committee'&&<div className="notice">
   <strong>Research was not approved.</strong>
   {r.repairs.filter((v:any)=>v.reviewStage==='committee').slice(-1).map((v:any)=><p key={v.findingId}>Last revision request · {v.problem}</p>)}
   <p>This study is closed. Check the review findings and start a new study to use the latest research rules.</p>
 </div>}
 {!z&&<p>{r.events.at(-1)?.message} · No approved allocation yet.</p>}
 {!z&&r.researchProgress?.macro&&<p>{r.researchProgress.macro.summary}</p>}
 {!z&&r.researchProgress?.assets&&<section><h3>Research Preview</h3><Matrix views={r.researchProgress.assets.views}/></section>}
 {r.methodology==='3.0-autonomous'&&<details><summary>Research searches</summary><p>Coverage: selected official releases and approved public observations.</p>
 {(r.tools??[]).filter((tool:any)=>tool.tool==='web_search').map((tool:any,i:number)=>
 <p key={i}>{tool.query} · {tool.returned.length} sources</p>)}</details>}
 {z&&<><details><summary>CIO brief &amp; research assignments</summary><p>{z.plan.focus}</p><p>{z.plan.macro}</p><p>{z.plan.assets}</p></details><p>{z.report.summary}</p><p>Views are relative to the strategic mix. Exclusions, cash needs and zero holdings can prevent implementation. Only approved changes in the allocation table affect the target.</p><p><b>Watch</b> · {z.report.monitor}</p><p>{z.report.risks}</p>
 <p><b>Risk assessment · {z.risk.status}</b> {z.risk.reason}</p>
 {r.profile.mode==='market'&&<p>External review covers public research and policy only. Private numerical checks run locally.</p>}
 {!r.private&&r.profile.mode!=='market'&&<button className="secondary" onClick={()=>save(r)}>Export study JSON</button>}</>}</section>
 {q&&<>
 {['1.0-five-asset','2.2-five-asset','3.0-autonomous'].includes(r.methodology) && <FiveAssetAllocation portfolio={q}/>}
 {['1.0-five-asset','2.2-five-asset','3.0-autonomous'].includes(r.methodology) && Array.isArray(z.lookup) && <section className="panel">
   <h2>Market evidence</h2>
   <p>Approved US first-party series. China and other regional research coverage remains limited.</p>
   <ul>{(z.lookup??[]).map((row:any)=><li key={row.id}>
     {row.indicator || row.id} · {row.originalOwner || row.source} · {row.status==='observed' ? row.date : 'Unavailable'}
   </li>)}</ul>
 </section>}
 <section className="panel"><h2>Global outlook · {z.macro.regime}</h2><p>{z.macro.summary}</p><p>{z.macro.countries}</p>
 <details><summary>Drivers, policies &amp; alternative paths</summary>{['drivers','policy','implications','base','bull','bear','risks','limits','evidence'].map(k=><p key={k}><b>{k}</b> · {String(z.macro[k])}</p>)}<p>{z.assets.scenarios}</p></details>
 {z.committee&&<p><b>Committee · {z.committee.status.replaceAll("_", " ")}</b> · {z.committee.reason}</p>}</section>
 {z.sources&&<section className="panel"><h3>Research sources</h3>
 {z.sources.map((source:any)=><details key={source.id}><summary>{source.title} · {source.date}</summary>
 <p>{source.summary}</p><a href={source.url} target="_blank" rel="noreferrer">{source.publisher}</a></details>)}
 </section>}
 <Matrix views={[...z.ratings, ...(z.sleeveRatings ?? [])]} marketTrends={z.marketTrends}/>
 {z.withheldRegions?.length > 0 && <p role="note"><strong>Regional equity ratings withheld</strong> · {z.withheldRegions.map((v:any)=>v.asset).join(', ')}. Direct regional fundamentals are unavailable. Class-level allocation still applies, with no regional tilt.</p>}
 <section className="panel"><h2>Personal allocation · {q.currency} {r.profile.capital.toLocaleString()}</h2><p>{z.strategist.rationale}</p>{z.strategist.scenarioAssumptions&&<p>{z.strategist.scenarioAssumptions}</p>}
 <div className="drGrid">{Object.entries({'Historical estimate · annual':q.expected,'Volatility':q.audit.vol,'Risk ceiling':q.audit.cap,'Return less goal':q.gap,'Feasible maximum':q.maximum,'Largest scenario loss':Math.max(...q.scenarios.map((s:any)=>s.loss))/r.profile.capital}).map(([k,v]:any)=><div key={k}><small>{k}</small><h3>{pct(v)}</h3></div>)}</div>
 <p>{q.audit.goalFeasible?'Goal within estimated range.':'Target exceeds the estimated feasible maximum.'} Estimates use 36 historical months, not a forward CMA. No guarantees.</p>
 <p>Illustrative ticket {q.ticket} · Extra cash {q.residual.toFixed(2)}. Fractional holdings assumed. Actual minimums, fees and eligibility unverified.</p>
 <p>Cash floor requested {pct(Math.max(r.profile.reserve,r.profile.liquidity))}{z.strategist.intensity&&` · Turnover budget up to 6% · ${z.strategist.intensity} intensity.`} Cash is assumed unremunerated in private mode. Scenarios are conditional illustrations with flat FX, zero cash interest and assumed duration. No probabilities.</p>
 <h3>Forward outlook · Illustrative scenarios</h3><Attribution portfolio={q} fiveAsset={['1.0-five-asset','2.2-five-asset','3.0-autonomous'].includes(r.methodology)}/></section>
 {z.lookup&&<section className="panel"><h3>Evidence ledger</h3>{(z.lookup??[]).map((f:any)=><details key={f.id}><summary>{f.id} · {f.date||f.status} · {f.indicator}</summary>{f.url&&<p>{f.value} {f.unit} · previous {f.previous} on {f.previousDate} · <a href={f.url}>{f.originalOwner || f.source}</a> · retrieved {f.retrieved} · release date unverified</p>}</details>)}
 <p>Geography codes · DM Canada, EU euro area, EM emerging ex China. Indirect exposures and hedging may be unknown. Research expires on evidence changes or the stated review date. Baseline history excludes current AI views.</p></section>}</>}
 </main></div>}
 </div>
}
