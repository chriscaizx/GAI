import { useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Home } from './Home';
import { Profile } from './Profile';
import { Desk } from './Desk';
import { History } from './History';
import { Strip } from './Strip';
import { useJourney } from './useJourney';
import { shared as publicMode } from './publicMode';
import replay from '../../docs/evidence/gai20_runtime/replay.json';
import chinaDemo from './demo/cn.json';
import usDemo from './demo/us.json';
import {ModelSettings} from './ModelSettings';
import './journey.css';
import './desk.css';

type Cfg = { mode: 'demo' | 'market'; feed: 'public' | 'demo' | 'market'; versions: any; registry: any; research: boolean; researchProvider?: string; homeMarket?: boolean };
const API = '/api';

async function jget<T>(url: string): Promise<T> {
  const r = await fetch(url, { headers: { Accept: 'application/json' } });
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
}

function App() {
  const [config, setConfig] = useState<Cfg | null>(null);
  const [cfgErr, setCfgErr] = useState<string | null>(null);
  const [market, setMarket] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [runs, setRuns] = useState<{ id: string; status: string; created: string }[]>([]);
  const [frozen, setFrozen] = useState<any>(null);
  const [z, setZ] = useState<any>(null);
  const [showCmp, setShowCmp] = useState(false);
  const [cmpBusy, setCmpBusy] = useState(false);
  const j = useJourney();
  const [p, setP] = useState<any>({
    country: 'US', capital: 100000, target: 0.08, risk: 'Conservative', horizon: 5,
    method: 'strategic', estimator: 'shrink',
    classes: ['Equity', 'Government', 'Gold', 'Commodities', 'Cash'],
    exclude: [], mode: 'demo', ai: false, liquidity: 0, reserve: 0, loss: null,
  });

  useEffect(() => {
    jget<Cfg>(`${API}/config`).then(c => {
      setConfig(c);
      setP((x: any) => ({ ...x, mode: c.mode }));
    }).catch(e => setCfgErr(String(e.message || e)));
  }, []);

  async function fetchMarket(mode: Cfg['mode'] | string = config?.feed || 'demo') {
    setBusy(true); setErr(null);
    try { setMarket(await jget(config?.homeMarket ? `${API}/home-market` : `${API}/market?country=US&mode=${encodeURIComponent(mode as string)}`)); }
    catch (e: any) { setErr(String(e.message || e)); }
    finally { setBusy(false); }
  }

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const r = await fetch(config?.homeMarket ? `${API}/home-market/refresh` : `${API}/refresh`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
      await fetchMarket();
    } catch (e: any) { setErr(String(e.message || e)); setBusy(false); }
  }

  useEffect(() => { if (!config)return; fetchMarket(config.feed); const timer=setInterval(()=>fetchMarket(config.feed),900000);return ()=>clearInterval(timer); }, [config]);

  useEffect(() => {
    if (!config) return;
    jget<any[]>(`${API}/research/runs`).then(a => setRuns(Array.isArray(a) ? a : [])).catch(() => {});
  }, [config, j.stage]);

  useEffect(() => {
    const raw = sessionStorage.getItem('journey.frozen');
    if (raw) { try { setFrozen(raw==='US'?usDemo:raw==='CN'?chinaDemo:replay); } catch {} }
  }, []);

  function loadArchived(country:'CN'|'US'='CN') {
    setFrozen(country==='US'?usDemo:chinaDemo); sessionStorage.setItem('journey.frozen', country);
  }
  async function reloadConfig(){
    const c=await jget<Cfg>(`${API}/config`);
    setConfig(c);
  }
  function clearArchived() { setFrozen(null); sessionStorage.removeItem('journey.frozen'); }

  const run = frozen||j.run;
  useEffect(()=>{setZ(null);setShowCmp(false);window.scrollTo(0,0)},[run?.id,j.stage]);
  useEffect(()=>{if(j.run?.profile)setP(j.run.profile)},[j.run?.id]);
  const verified = run && run.status === 'VERIFIED';
  const deskRun = frozen || (j.stage !== 'LANDING' ? run : null);

  async function send(action: 'resume' | 'cancel') {
    try { action === 'resume' ? j.resume() : j.cancel(); } catch (e: any) { setErr(String(e.message || e)); }
  }

  async function preview() {
    if (!run?.profile) return;
    setCmpBusy(true); setErr(null);
    try {
      const { loss, reserve, liquidity, ...rest } = run.profile;
      const r = await fetch(`${API}/preview`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(rest) });
      if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
      const data=await r.json();if(data.meta?.hash!==run.snapshot)throw Error("Snapshot changed. Baseline comparison unavailable.");setZ(data); setShowCmp(true);
    } catch (e: any) { setErr(String(e.message || e)); }
    finally { setCmpBusy(false); }
  }

  const researchOn = !!config?.research && !frozen;
  const secondary = !!frozen || j.stage !== 'LANDING';

  if (!config && !cfgErr) return <div className="journeyBody"><p>Loading…</p></div>;
  if (cfgErr) return <div className="journeyBody"><p role="alert">Config error: {cfgErr}</p></div>;

  return (
    <div className="journeyRoot">
      {secondary && (
        <header className="journeyNav">
          <button onClick={() => frozen?clearArchived():j.back()} disabled={j.busy}>Back</button>
          <button onClick={() => { clearArchived(); j.home(); j.begin(); }} disabled={j.busy}>New research</button>
          <button onClick={() => { clearArchived(); j.home(); }}>Home</button>
          <label>Saved studies
            <select value="" onChange={e => { const id = e.target.value; if (id) { clearArchived(); j.open(id); } }}>
              <option value="">—</option>
              {runs.map(x => <option key={x.id} value={x.id}>{x.created} · {x.status}</option>)}
            </select>
          </label>
        </header>
      )}

      {j.stage === 'LANDING' && !frozen && (
        <>{!publicMode&&<ModelSettings provider={config?.researchProvider} onChange={reloadConfig} openDemo={loadArchived}/>}
        <Home market={market} start={j.begin} refresh={refresh} busy={busy || j.busy} error={err || j.error} /></>
      )}

      {frozen && <div className="notice">Archived demonstration · research date {frozen.created?.slice(0,10)} · public evidence and synthetic portfolio history · independent of current inputs. No new research.</div>}
      {secondary && (err||j.error) && <div role="alert" className="notice">{err||j.error}</div>}
      {!frozen && (j.stage === 'MANDATE') && (
        <Profile
          offline={!researchOn} p={p} setP={setP} busy={j.busy} error={j.error || err}
          registry={config!.registry}
          submit={() => researchOn ? j.submit(p) : loadArchived(p.country==='US'?'US':'CN')}
        />
      )}

      {!frozen && j.stage === 'MANDATE' && (
        <div className="offlinePanel">
          {config!.mode === 'demo' && <div className="notice synthetic">Synthetic demo data — results are hypothetical.</div>}
          {publicMode && <div className="notice">Enter hypothetical amounts only.</div>}
          {researchOn && config?.researchProvider && <p>Research provider · {config.researchProvider}</p>}
          {!researchOn && (
            <div className="notice offline">
              AI research is offline. You may load a frozen archived replay instead.
              <button onClick={()=>loadArchived()}>Load China demo</button>
            </div>
          )}
          <button onClick={()=>loadArchived()}>Open China demo (archived)</button>
          <button onClick={()=>loadArchived('US')}>Open US demo (archived)</button>
        </div>
      )}

      {deskRun && (frozen || j.stage !== 'LANDING') && (
        <div className="journeyBody">
          <Desk r={deskRun} send={send} open={j.open} busy={j.busy} versions={config!.versions} />
          {verified && (
            <section className="comparison">
              <button onClick={() => (showCmp ? setShowCmp(false) : preview())} disabled={cmpBusy}>
                {showCmp ? 'Hide' : 'Show'} quantitative baseline
              </button>
              {showCmp && z && z.meta && run && z.meta.hash === run.snapshot && (
                <>
                  <Strip z={z} />
                  <History z={z} />
                </>
              )}
              {showCmp && z && run && z.meta?.hash !== run.snapshot && (
                <p className="notice">Comparison snapshot mismatch — not rendered.</p>
              )}
            </section>
          )}
        </div>
      )}

      {secondary && (
        <footer className="methodology">
          <details><summary>Methodology</summary>Strategic weights use historical estimates. Approved research guides bounded tilts. Scenarios are illustrations. The baseline omits tactical views and advanced constraints. Educational use only.</details>
        </footer>
      )}
    </div>
  );
}

createRoot(document.getElementById('root')!).render(<App />);
