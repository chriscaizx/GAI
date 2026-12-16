import {shared} from './publicMode'
import {Desk} from './Desk'
import {useMarket} from './useMarket';
import {Insights} from './Insights';
import replay from '../../docs/evidence/published-replay.json';
import './desk.css';
import {Strip} from './Strip';
import React, {useState, useEffect, useRef, useCallback} from 'react';
import {createRoot} from 'react-dom/client';
import {Frame, Overview} from './Frame';
import {Builder} from './Builder';
import {Charts} from './Charts';

const defaultP: any = {
  country: 'US', capital: 100000, target: 0.08, risk: 'Conservative', horizon:5, method:'strategic', estimator:'shrink',
  classes: ['Equity','Government','Credit','Gold','REITs','Cash'],
  exclude: [], mode: 'demo', ai: false,
};

function App({config}:{config:any}) {
  const [page, setPage] = useState<any>(sessionStorage.getItem('desk.page')==='Desk'?'Desk':'Overview');
  const [p, setP] = useState<any>({...defaultP,mode:config.mode});
  const [z, setZ] = useState<any>(null);
  const [generation,setGeneration]=useState(0)
  const {market,marketError,busy:refreshing,refresh,version}=useMarket(p.country,p.mode,generation);
  const [changed,setChanged]=useState(false)
  useEffect(()=>{
    if(p.mode!=='market'||!version)return
    const id=setInterval(async()=>{try{
      const data=await (await fetch('/api/config')).json()
      if(data.versions?.[p.country]!==version)setGeneration(g=>g+1)
    }catch{}},60000)
    return ()=>clearInterval(id)
  },[p.country,p.mode,version])
  const [error, setError] = useState<string>('');
  const [busy, setBusy] = useState<boolean>(false);
  const [tab, setTab] = useState<any>('Summary');
  const [runs, setRuns] = useState<any[]>([]);
  const [current, setCurrent] = useState<any>(null);
  const [events, setEvents] = useState<string[]>([]);
  const [reports, setReports] = useState<any>({});
  const [status, setStatus] = useState<string>('');
  const [progress, setProgress] = useState<string>('');
  const abortRef = useRef<AbortController | null>(null);
  const previewRef = useRef<number>(0);
  const timerRef = useRef<any>(null);
  const pollRef = useRef<any>(null);
  const pollTokenRef = useRef<number>(0);
  const mountedRef = useRef<boolean>(true);

  const opening=useRef(false);
  React.useLayoutEffect(()=>{window.scrollTo(0,0)},[page]);
  const go = useCallback((pg: string) => {sessionStorage.setItem("desk.page",pg);setPage(pg)}, []);

  useEffect(() => {
    mountedRef.current = true;
    return () => { mountedRef.current = false; };
  }, []);

  const cancelPoll = useCallback(() => {
    pollTokenRef.current += 1;
    if (pollRef.current) { clearTimeout(pollRef.current); pollRef.current = null; }
  }, []);

  const cancelPreview = useCallback(() => {
    previewRef.current += 1;
    if (abortRef.current) { abortRef.current.abort(); abortRef.current = null; }
    if (timerRef.current) { clearTimeout(timerRef.current); timerRef.current = null; }
  }, []);

  const runPreview = useCallback(async (pp: any) => {
    cancelPreview();
    const token = previewRef.current;
    const ac = new AbortController();
    abortRef.current = ac;
    setBusy(true); setError('');
    try {
      const r = await fetch('/api/preview', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(pp), signal: ac.signal,
      });
      if(!r.ok){const b=await r.json();throw new Error(typeof b.detail==='string'? b.detail:'Check your inputs and data availability.')}
      const data = await r.json();
      if (token !== previewRef.current || !mountedRef.current) return;
      setZ(data);
    } catch (e: any) {
      if (e.name === 'AbortError') return;
      if (token !== previewRef.current || !mountedRef.current) return;
      setError(String(e.message || e)); setZ(null);
    } finally {
      if (token === previewRef.current && mountedRef.current) setBusy(false);
    }
  }, [cancelPreview]);

  useEffect(() => {
    setChanged(Boolean(version && z && z.meta.hash!==version))
  }, [version,z]);

  useEffect(() => {
    if(opening.current){opening.current=false;return;}
    if (timerRef.current) clearTimeout(timerRef.current);
    timerRef.current = setTimeout(() => { runPreview(p); }, 400);
    return () => { if (timerRef.current) clearTimeout(timerRef.current); };
  }, [p, runPreview]);

  const onEdit = (patch: any) => {
    cancelPreview();
    cancelPoll();
    setZ(null); setReports({}); setEvents([]); setStatus(''); setProgress('');
    setCurrent(null); setError(''); setBusy(true);
    setP((prev: any) => ({...prev, ...patch}));
  };

  const loadRuns = useCallback(async () => {
    try {
      const r = await fetch('/api/runs');
      if (!r.ok) throw new Error(`runs ${r.status}`);
      const data = await r.json();
      if (mountedRef.current) setRuns(data || []);
    } catch (e: any) { if (mountedRef.current) setError(String(e.message || e)); }
  }, []);

  const poll = useCallback(async (id: string) => {
    const token = ++pollTokenRef.current;
    const tick = async () => {
      if (token !== pollTokenRef.current || !mountedRef.current) return;
      try {
        const r = await fetch(`/api/runs/${id}`);
        if(!r.ok){const b=await r.json();throw new Error(typeof b.detail==='string'? b.detail:'Check your inputs and data availability.')}
        const run = await r.json();
        if (token !== pollTokenRef.current || !mountedRef.current) return;
        setCurrent(run); setStatus(run.status); setEvents(run.events || []);
        setReports(run.reports || {}); if (run.z) {setZ(run.z); if(JSON.stringify(run.z.p)!==JSON.stringify(p)){opening.current=true;setP({...defaultP,...run.z.p})}}
        if (run.error) setError(run.error);
        if (run.status === 'RUNNING') {
          pollRef.current = setTimeout(tick, 1200);
        } else {
          setProgress('');
          setBusy(false); loadRuns();
        }
      } catch (e: any) {
        if (token !== pollTokenRef.current || !mountedRef.current) return;
        setError(String(e.message || e)); setBusy(false);
      }
    };
    tick();
  }, [loadRuns,p]);

  const generate = async () => {
    cancelPoll(); cancelPreview();
    const ticket=pollTokenRef.current;setCurrent(null);setStatus('');
    setBusy(true); setError(''); setReports({}); setEvents([]); setProgress('starting');
    try {
      const r = await fetch('/api/runs', {
        method: 'POST', headers: {'Content-Type': 'application/json','X-Snapshot':z.meta.hash},
        body: JSON.stringify(p),
      });
      if(!r.ok){const b=await r.json();throw new Error(typeof b.detail==='string'? b.detail:'Check your inputs and data availability.')}
      const run = await r.json();
      if (!mountedRef.current || ticket!==pollTokenRef.current) return;
      setCurrent(run); setStatus(run.status); setEvents(run.events || []);
      setReports(run.reports || {}); setProgress('running');
      setPage('Workspace'); setTab('Research');
      poll(run.id);
    } catch (e: any) { if (mountedRef.current && ticket===pollTokenRef.current) { setError(String(e.message || e)); setBusy(false); } }
  };

  const resume = async () => {
    if (!current) return;
    setError('');
    try {
      const r = await fetch(`/api/runs/${current.id}/resume`, {method: 'POST'});
      if (!r.ok) throw new Error(`resume ${r.status}`);
      const run = await r.json();
      if (!mountedRef.current) return;
      setCurrent(run); setStatus(run.status); setProgress('running');
      poll(run.id);
    } catch (e: any) { if (mountedRef.current) setError(String(e.message || e)); }
  };

  const exportJSON = () => {
    if (!current) return;
    const blob = new Blob([JSON.stringify(current, null, 2)], {type: 'application/json'});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = `run-${current.id}.json`; a.click();
    URL.revokeObjectURL(url);
  };

  const openRun = (id: string) => {
    cancelPreview(); cancelPoll();
    setZ(null); setError(''); setReports({}); setEvents([]); setStatus(''); setProgress('');
    setCurrent(null);setTab('Summary');setBusy(true); setPage('Workspace'); poll(id);
  };

  const validZ = !!(z && z.result && typeof z.result.ret === 'number');
  const privatePreview=p.mode==='market'&&!config.savePrivate
  const researchDisabled = busy || !validZ || changed || privatePreview || refreshing;

  const renderOverview = () => (<Overview market={market} go={go} refresh={refresh} busy={refreshing} marketError={marketError} />);

  const renderBuilder = () => (
    <><div className="panel"><button className="btn" onClick={()=>go('Desk')}>AI research desk →</button> <span>Use the mandate below for a new study. Preview shows quantitative baseline only.</span></div><Builder registry={config.registry} p={p} setP={onEdit} go={go} preview={z} error={error} busy={busy} /></>
  );

  const renderWorkspace = () => {
    const res = z?.result;
    const warnings = z?.warnings || [];
    const detail = typeof current?.detail === 'string' ? current.detail : (typeof z?.detail === 'string' ? z.detail : '');
    return (
      <div className="panel desk">
        <div className="row" style={{justifyContent: 'space-between'}}>
          <h2>Workspace</h2>
          <div className="row">
            <button className="btn secondary" onClick={() => setPage('Build')}>Edit inputs</button>
            <button className="btn" onClick={shared?()=>go('Desk'):generate} disabled={researchDisabled || status==='RUNNING'}>Generate research</button>
            <button className="btn secondary" onClick={exportJSON} disabled={current?.status!=='COMPLETED' || current?.z?.meta.mode==='market'}>Export JSON</button>
            <button className="btn secondary" onClick={() => window.print()}>Print</button>
          </div>
        </div>
        {changed&&<div className="notice">Earlier snapshot · preserved for review. <button onClick={()=>onEdit({})}>Recalculate latest</button></div>}
        {privatePreview&&<p className="notice">Private preview · local analysis only. Saving requires data rights. No market data is sent to AI.</p>}
        {status && <div className="muted">Status: {status} {progress && `· ${progress}`}</div>}
        {!validZ && <div className="notice">Preview pending or invalid. Edit inputs to refresh.</div>}
        {res && <><div className="muted">{z.p.risk} · {z.meta.currency} · {z.meta.mode==='demo'?'Synthetic demo':'Private market study'} · {z.meta.asof} · {status||'Preview · not yet reviewed'}</div>
        <Strip z={z}/>
        {z.version&&<p className="muted">{z.p.method==='goal'?'Goal-aware':'Strategic'} · {z.p.horizon===10?'10+':z.p.horizon} years · {z.p.estimator==='shrink'?'Median shrinkage':'Historical mean'} · 36 months · annual volatility cap {(z.riskCap*100).toFixed(0)}% · month-end drawdown</p>}
        <details><summary>Data sources &amp; limitations</summary>{z.meta.mode==='demo'?'Synthetic simulation':z.meta.source} — {z.meta.notes.join(' · ')}
        <p>Research proxies only. Access and hedging unverified. Regional exclusions apply to equity sleeves only. Real estate can overlap with equities, and commodities with gold.</p>
        {z.meta.sources?.map((a:any,i:number)=><div key={i}>{z.meta.names[i]} · {a.code} · {a.basis} · {a.timestamp}</div>)}</details></>}
        {tab==='Research' && warnings.length > 0 && (
          <div className="notice">{warnings.map((w: string, i: number) => <div key={i}>{w}</div>)}</div>
        )}
        {detail && <div className="notice">Detail: {detail}</div>}
        <div className="tabs">
          {['Summary', 'Analytics', 'Compare', 'Stress', 'Research'].map(t => (
            <button key={t} className={tab === t ? 'active' : ''} onClick={() => setTab(t)}>{t}</button>
          ))}
        </div>
        {tab !== 'Research' && z && <Charts z={z} tab={tab} />}
        {z && (tab==='Summary'||tab==='Research') && <Insights z={z}/>}
        {tab === 'Research' && (
          <div>
            {!current && !privatePreview && <p>Generate research to run market, strategy, risk and report checks. {p.ai?'DeepSeek · synthetic study only':'Offline · deterministic local reports'}</p>}
            {status && status !== 'COMPLETED' && status !== 'EXHAUSTED' && (
              <div className="row">
                <div className="muted">Progress: {status}</div>
                {status === 'PAUSED' && <button className="btn" onClick={resume}>Resume</button>}
                {!current && <div className="muted">Preview only. Generate research to run.</div>}
              </div>
            )}
            {current && <div className="muted">{current.status==='COMPLETED' ? 'Automated checks complete · owner review required' : 'Report withheld until checks pass'}</div>}
            {events.length > 0 && (
              <div className="panel">
                <details><summary>Events and audit</summary>
                {events.map((ev, i) => <div key={i} className="muted">· {ev.startsWith('snapshot ') ? 'Data snapshot recorded' : ev}</div>)}</details>
              </div>
            )}
            {Object.keys(reports).length > 0 && (
              <div className="reports">
                {Object.entries(reports).map(([k, v]: [string, any]) => (
                  <div key={k} className="panel">
                    <div className="row"><strong>{k.toUpperCase()} {v.verdict}</strong> {v.pending && <span className="muted">· pending</span>}</div>
                    {v.text && <div>{v.text}</div>}
                    {v.source && <div className="muted">Source: {v.source}</div>}
                    {v.notes && <div className="muted">Notes: {v.notes}</div>}
                    {v.evidence?.length > 0 && (
                      <div className="muted">Evidence: {v.evidence.join('; ')}</div>
                    )}
                    {v.template && <div className="muted">Template: {v.template} {v.real === false ? '(local)' : '(real)'}</div>}
                  </div>
                ))}
              </div>
            )}
            {current?.z && (
              <div className="muted"><details><summary>Run and data identifiers</summary>Run {current.id}<br/>Snapshot SHA-256 · <code>{current.z?.meta?.hash}</code></details></div>
            )}
          </div>
        )}
        {error && <div className="error">{error}</div>}
      </div>
    );
  };

  const renderSaved = () => (
    <div className="panel">
      <div className="row" style={{justifyContent: 'space-between'}}>
        <h2>Saved runs</h2>
        <button className="btn secondary" onClick={loadRuns}>Refresh</button>
      </div>
      {runs.length === 0 && <div className="muted">No runs yet.</div>}
      {runs.map(r => (
        <div key={r.id} className="row" style={{justifyContent: 'space-between'}}>
          <div className="muted">{r.id} · {r.country} · {r.risk} · {r.status} · {new Date(r.created*1000).toLocaleString()}</div>
          <button className="btn" onClick={() => openRun(r.id)}>Open</button>
        </div>
      ))}
      {error && <div className="error">{error}</div>}
    </div>
  );

  const renderMethodology = () => (
    <div className="panel">
      <h2>Methodology</h2>
      <details className="panel" style={{overflowWrap:"anywhere"}}>
        <summary>Recorded DeepSeek study · synthetic CNY example</summary>
        <p>Offline replay of a prior run, separate from your inputs. Moderate risk · 12% goal. A simulated interruption before risk review tests checkpoint recovery. The controller recomputes facts for the selected evidence.</p>
        {Object.entries(replay.reports).map(([key,item])=><p key={key}><b>{key.toUpperCase()}</b> · {item.text}<br/><small>Evidence · {item.evidence.join(' · ')}</small></p>)}
        <details><summary>Replay events</summary>{replay.final.map((x,i)=><div key={i}>{x}</div>)}</details>
      </details>
      <p>Educational portfolio construction using deterministic demo data or verified market data when available.</p>
      <p>Optimisation selects the portfolio with <strong>minimum squared distance to the strategic anchor</strong> subject to annual volatility ceilings of <strong>8% / 14% / 22%</strong>.</p>
      <p>Covariance estimated with <strong>Ledoit-Wolf shrinkage</strong>. Estimates use the last 36 completed months. Annual arithmetic means are optionally shrunk halfway to the non-cash median and bounded between −20% and +25%. Cash is separate. The goal-aware variant penalises squared shortfalls without relaxing limits. A short horizon triggers a suitability review.</p>
      <p>Current-weight simulation applies the selected weights retrospectively. Walk-forward recomputes weights monthly from the prior 36 returns. Both exclude fees and taxes. Month-end drawdown misses intramonth losses. Benchmarks follow the investor base plus global 60/40. The synthetic study spans 2013–2025 and uses simulated domestic proxies. The recorded example below is archived v1.0.</p><p></p>
      <p>API rates use decimals. The benchmark holds 60% global equities and 40% government bonds. Sharpe uses excess over simulated cash or a lagged local rate reference. Calmar divides CAGR by absolute maximum drawdown. Missing inputs remain unavailable. KPIs include annualised return, volatility, max drawdown, Sharpe.</p>
      <p>The original four-role workspace only sends synthetic studies. The AI Desk uses public indicators and local risk calculations. Agents select evidence and pass research notes to one another. The controller renders verified facts and withholds free-form drafts. Offline runs use deterministic rules. Completion carries no human approval.</p>
    </div>
  );

  useEffect(() => { if (page === 'Saved') loadRuns(); }, [page, loadRuns]);

  useEffect(() => () => { cancelPoll(); cancelPreview(); }, [cancelPoll, cancelPreview]);

  const renderPage = () => {
    switch (page) {
      case 'Overview': return renderOverview();
      case 'Desk': return <Desk p={p} go={go} available={config.research}/>
      case 'Build': return renderBuilder();
      case 'Workspace': return renderWorkspace();
      case 'Saved': return renderSaved();
      case 'Methodology': return renderMethodology();
      default: return renderOverview();
    }
  };

  return (
    <Frame page={page} go={go}>
      {shared&&<p className="notice">Public beta · Synthetic prices · Educational use only. Use hypothetical amounts. Studies are stored on the host for up to 24 hours. Access stays in this tab.</p>}
      {renderPage()}
    </Frame>
  );
}

const el = document.getElementById('root');
if(el){
 const root=createRoot(el)
 fetch('/api/config').then(r=>{if(!r.ok)throw Error();return r.json()}).then(config=>root.render(<App config={config}/>)).catch(()=>root.render(<p role="alert">Service unavailable. Check the local server and reload.</p>))
}
export default App;
