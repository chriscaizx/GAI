import React, { useMemo } from 'react';
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  CircleAlert,
  Loader2,
  MapPin,
  Sparkles,
} from 'lucide-react';
import ReactECharts from './ResponsiveChart';

export type PageKey = 'Overview' | 'Build' | 'Workspace' | 'Saved' | 'Methodology';

type NavItem = { key: PageKey; label: string };
const NAV: NavItem[] = [
  { key: 'Overview', label: 'Overview' },
  { key: 'Build', label: 'Build' },
  { key: 'Workspace', label: 'Workspace' },
  { key: 'Saved', label: 'Saved' },
  { key: 'Methodology', label: 'Methodology' },
];

const styles = `
:root{
  --ink:#102d3c;
  --teal:#007e73;
  --ice:#f2f6f7;
  --coral:#b94a33;
  --line:#dce5e7;
  --muted:#657781;
  --white:#fff;
  --shadow:0 18px 48px rgba(16,45,60,.10);
}
*{box-sizing:border-box}
html{background:var(--ice);scroll-behavior:smooth}
body{
  margin:0;
  color:var(--ink);
  background:var(--ice);
  font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
  font-size:15px;
  line-height:1.5;
  -webkit-font-smoothing:antialiased;
}
button,input,select,textarea{font:inherit}
button{cursor:pointer}
button:disabled{cursor:not-allowed;opacity:.58}
input:not([type=checkbox]),select,textarea{
  width:100%;
  color:var(--ink);
  background:#fff;
  border:1px solid var(--line);
  border-radius:8px;
  padding:10px 12px;
  outline:none;
}
input:focus,select:focus,textarea:focus{
  border-color:var(--teal);
  box-shadow:0 0 0 3px rgba(0,126,115,.12);
}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th{
  color:var(--muted);
  font-size:11px;
  font-weight:700;
  letter-spacing:.08em;
  text-align:left;
  text-transform:uppercase;
  border-bottom:1px solid var(--line);
  padding:10px 12px;
  white-space:nowrap;
}
td{padding:12px;border-bottom:1px solid #edf2f3;vertical-align:top}
.app-shell{min-height:100vh}
.app-main{width:min(1220px,calc(100% - 32px));margin:0 auto;padding:28px 0 54px}
.panel{
  background:#fff;
  border:1px solid var(--line);
  border-radius:8px;
  padding:22px;
}
.btn,.secondary{
  display:inline-flex;
  align-items:center;
  justify-content:center;
  gap:8px;
  min-height:42px;
  border-radius:8px;
  padding:10px 16px;
  font-weight:700;
  text-decoration:none;
  border:1px solid transparent;
  transition:transform .18s ease,background .18s ease,border-color .18s ease;
}
.btn{color:#fff;background:var(--teal);border-color:var(--teal)}
.btn:hover{background:#00685f}
.secondary{color:var(--ink);background:#fff;border-color:var(--line)}
.secondary:hover{border-color:var(--teal);color:var(--teal)}
.row{display:flex;flex-wrap:wrap;gap:12px;align-items:center}
.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}
.muted{color:var(--muted)}
.label{
  display:block;
  margin-bottom:6px;
  color:var(--muted);
  font-size:11px;
  font-weight:800;
  letter-spacing:.09em;
  text-transform:uppercase;
}
.notice{
  display:flex;
  gap:10px;
  align-items:flex-start;
  padding:13px 14px;
  color:#0f5f57;
  background:#e9f5f3;
  border:1px solid #c7e4e0;
  border-radius:8px;
}
.error{
  display:flex;
  gap:10px;
  align-items:flex-start;
  padding:13px 14px;
  color:#8a3322;
  background:#fbece8;
  border:1px solid #e9c5bc;
  border-radius:8px;
}
.tabs{display:flex;gap:8px;flex-wrap:wrap}
.tabs button{
  border:1px solid var(--line);
  background:#fff;
  color:var(--muted);
  border-radius:8px;
  padding:9px 13px;
  font-weight:700;
}
.tabs button.active{color:var(--teal);border-color:var(--teal);background:#edf7f5}
.tablewrap{overflow-x:auto;border:1px solid var(--line);border-radius:8px;background:#fff}
.topbar{
  position:sticky;
  top:0;
  z-index:20;
  background:rgba(255,255,255,.96);
  border-bottom:1px solid var(--line);
  backdrop-filter:blur(14px);
}
.top-inner{
  width:min(1220px,calc(100% - 32px));
  min-height:72px;
  margin:0 auto;
  display:flex;
  align-items:center;
  justify-content:space-between;
  gap:18px;
}
.brand{display:flex;align-items:center;gap:11px;color:var(--ink);text-decoration:none;min-width:max-content}
.brand-name{font-weight:800;letter-spacing:-.02em;line-height:1.1}
.brand-sub{display:block;color:var(--muted);font-size:11px;font-weight:600;letter-spacing:.12em;text-transform:uppercase}
.desktop-nav{display:flex;align-items:center;gap:4px}
.nav-btn{
  position:relative;
  border:0;
  background:transparent;
  color:var(--muted);
  padding:25px 12px 22px;
  font-weight:750;
  white-space:nowrap;
}
.nav-btn:hover{color:var(--ink)}
.nav-btn.active{color:var(--ink)}
.nav-btn.active::after{
  content:"";
  position:absolute;
  left:12px;right:12px;bottom:0;
  height:3px;
  background:var(--teal);
  border-radius:3px 3px 0 0;
}
.local-pill{
  display:inline-flex;
  align-items:center;
  gap:7px;
  padding:7px 10px;
  border:1px solid var(--line);
  border-radius:999px;
  background:var(--ice);
  color:var(--muted);
  font-size:12px;
  font-weight:750;
  white-space:nowrap;
}
.local-dot{width:7px;height:7px;border-radius:50%;background:var(--teal);box-shadow:0 0 0 4px rgba(0,126,115,.12)}
.mobile-nav{display:none}
@media (max-width:900px){
  .topbar{position:static}
  .desktop-nav,.topbar .local-pill{display:none}
  .mobile-nav{
    display:grid;
    grid-template-columns:repeat(5,1fr);
    gap:4px;
    padding:8px 10px;
    background:#fff;
    border-top:1px solid var(--line);
    position:sticky;
    top:0;
    z-index:30;
  }
  .mobile-nav button{
    border:0;background:transparent;color:var(--muted);
    border-radius:8px;padding:7px 4px;font-size:11px;font-weight:750;
  }
  .mobile-nav button.active{background:var(--ice);color:var(--teal)}
  .app-main{width:min(1220px,calc(100% - 24px));padding:18px 0 36px}
}
@media (max-width:800px){.grid2{grid-template-columns:1fr}}
@media (max-width:520px){
  .panel{padding:18px}
  .brand-name{font-size:14px}
  .top-inner{min-height:64px}
}
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{scroll-behavior:auto!important;transition:none!important;animation:none!important}
}
@media print{
  .topbar,.mobile-nav,.btn,.secondary{display:none!important}
  body{background:#fff}
  .app-main{width:100%;padding:0}
  .panel{border:0;padding:0 0 18px;break-inside:avoid}
}
`;

function GaiMark() {
  return (
    <svg width="38" height="38" viewBox="0 0 44 44" role="img" aria-label="GAI geometric mark">
      <rect width="44" height="44" rx="10" fill="#007e73" />
      <path d="M12 30V14h13l-3 5h-5v11H12z" fill="#fff" opacity=".96" />
      <path d="M14 31l8-20 5 2-8 20-5-2z" fill="#9ed8d1" opacity=".95" />
      <path d="M27 14h5v11l-8 5-4-4 4-3 3 2V14z" fill="#d8f0ed" />
      <circle cx="32" cy="13" r="2.4" fill="#b94a33" />
    </svg>
  );
}

export function Frame({ page, go, children }: { page: PageKey; go: (p: PageKey) => void; children: React.ReactNode }) {
  return (
    <div className="app-shell">
      <style>{styles}</style>
      <header className="topbar">
        <div className="top-inner">
          <button className="brand" onClick={() => go('Overview')} aria-label="Go to overview">
            <GaiMark />
            <span>
              <span className="brand-name">Global Allocation AI</span>
              <span className="brand-sub">Local research desk</span>
            </span>
          </button>
          <nav className="desktop-nav" aria-label="Primary">
            {NAV.map((n) => (
              <button key={n.key} className={`nav-btn ${page === n.key ? 'active' : ''}`} onClick={() => go(n.key)}>
                {n.label}
              </button>
            ))}
          </nav>
          <span className="local-pill"><span className="local-dot" /> Local educational model</span>
        </div>
      </header>


      <nav className="mobile-nav" aria-label="Mobile primary">
        {NAV.map((n) => (
          <button key={n.key} className={page === n.key ? 'active' : ''} onClick={() => go(n.key)}>{n.label}</button>
        ))}
      </nav>
      <main className="app-main">{children}</main>
    </div>
  );
}

type OverviewMarket = {
  meta?: { asof?: string; source?: string; mode?: string; currency?: string; hash?: string; notes?: string[] };
  recent?: number[];
  macro?: string[];
};

const NAMES = ['US Equity','China Equity','UK Equity','Europe ex-UK','Japan Equity','Other Developed','Emerging ex-China','US Treasuries','Global Gov.','Global Credit','Gold','Commodities','Global REITs','Local Cash'];
const IDS = ['US','CN','GB','EU','JP','DM','EM','UST','GOV','IG','GOLD','CMD','REIT','CASH'];

function HeroArt() {
  return (
    <svg className="frx-hero-art" viewBox="0 0 560 420" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
      <defs>
        <linearGradient id="frxRibbon" x1="0" x2="1" y1="0" y2="1">
          <stop offset="0" stopColor="#62b7ad" stopOpacity=".15" />
          <stop offset=".55" stopColor="#9ed8d1" stopOpacity=".75" />
          <stop offset="1" stopColor="#f2f6f7" stopOpacity=".12" />
        </linearGradient>
        <linearGradient id="frxLine" x1="0" x2="1">
          <stop offset="0" stopColor="#43a89d" />
          <stop offset="1" stopColor="#d8f0ed" />
        </linearGradient>
      </defs>
      <g fill="none" strokeLinecap="round">
        {Array.from({ length: 11 }).map((_, i) => (
          <path key={i} d={`M-40 ${82+i*27} C90 ${30+i*20} 176 ${145+i*10} 286 ${92+i*16} S474 ${38+i*22} 610 ${112+i*13}`}
            stroke="url(#frxLine)" strokeWidth={i === 5 ? 1.8 : .8} opacity={.18 + i*.045} />
        ))}
      </g>
      <path d="M40 318 L150 244 L222 276 L310 174 L390 232 L520 116 L520 390 L40 390 Z" fill="url(#frxRibbon)" />
      <g stroke="#b7ddd8" strokeWidth="1" opacity=".72">
        {Array.from({ length: 13 }).map((_, i) => <line key={`v${i}`} x1={42+i*40} y1="116" x2={42+i*40} y2="390" />)}
        {Array.from({ length: 8 }).map((_, i) => <line key={`h${i}`} x1="40" y1={132+i*32} x2="520" y2={132+i*32} />)}
      </g>
      <polyline points="40,318 150,244 222,276 310,174 390,232 520,116" fill="none" stroke="#e7f5f2" strokeWidth="3" />
      {[[150,244],[310,174],[520,116]].map(([x,y]) => <circle key={`${x}`} cx={x} cy={y} r="5" fill="#007e73" stroke="#d8f0ed" strokeWidth="2" />)}
      <g fill="#d8f0ed" opacity=".8">
        <circle cx="92" cy="92" r="2.5"/><circle cx="246" cy="72" r="2"/><circle cx="452" cy="76" r="2.8"/><circle cx="496" cy="266" r="2"/>
      </g>
    </svg>
  );
}

export function Overview({ market, go }: { market: OverviewMarket | null; go: (p: PageKey) => void }) {
  const rows = useMemo(() => {
    const recent = market?.recent;
    if (!Array.isArray(recent) || recent.length !== 14) return [];
    return recent.map((v, i) => ({ id: IDS[i], name: (market?.meta as any)?.names?.[i]||NAMES[i], value: Number(v) || 0 }))
      .sort((a, b) => b.value - a.value);
  }, [market]);

  const max = rows.length ? Math.max(...rows.map(r => Math.abs(r.value)), .001) : 1;
  const leader = rows[0];
  const laggard = rows[rows.length - 1];
  const pct = (n: number) => `${n >= 0 ? '+' : ''}${(n * 100).toFixed(1)}%`;
  const option = rows.length ? {
    grid: { left: 8, right: 58, top: 18, bottom: 8, containLabel: true },
    xAxis: { type: 'value', show: false, min: -max, max: max },
    yAxis: { type: 'category', inverse: true, data: rows.map(r => r.name), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: '#dce8ea', width: 105, overflow: 'truncate' } },
    tooltip: { confine:true, valueFormatter: (v: number) => pct(v), backgroundColor: '#102d3c', borderWidth: 0, textStyle: { color: '#fff' } },
    series: [{
      type: 'bar', data: rows.map(r => ({ value: r.value, itemStyle: { color: r.value >= 0 ? '#43a89d' : '#c96853', borderRadius: 4 } })),
      barWidth: 9, label: { show: true, position: 'right', formatter: (p: { value: number }) => pct(p.value), color: '#eef6f6', fontWeight: 700 }
    }]
  } : null;

  return (
    <div className="frx-page">
      <style>{`
.frx-hero{position:relative;min-height:430px;overflow:hidden;border-radius:8px;background:#102d3c;color:#fff;box-shadow:var(--shadow);padding:54px;display:grid;grid-template-columns:minmax(0,1.02fr) minmax(320px,.98fr);align-items:center}
.frx-hero::after{content:"";position:absolute;inset:0;background:radial-gradient(circle at 82% 18%,rgba(0,126,115,.28),transparent 38%),linear-gradient(90deg,rgba(16,45,60,.98) 0%,rgba(16,45,60,.82) 42%,rgba(16,45,60,.25) 100%);pointer-events:none}
.frx-copy{position:relative;z-index:2;max-width:610px}.frx-kicker{display:flex;align-items:center;gap:8px;color:#9ed8d1;font-size:12px;font-weight:800;letter-spacing:.13em;text-transform:uppercase}
.frx-title{margin:18px 0 18px;font-size:clamp(38px,6vw,66px);line-height:.98;letter-spacing:-.055em;font-weight:780}
.frx-title em{font-family:Georgia,"Times New Roman",serif;color:#62b7ad;font-weight:500;letter-spacing:-.03em}
.frx-lede{margin:0 0 28px;color:#c9d8dc;font-size:17px;max-width:540px}.frx-actions{display:flex;gap:12px;flex-wrap:wrap}.frx-ghost{background:transparent;border-color:rgba(255,255,255,.32);color:#fff}.frx-hero-art{position:absolute;right:0;top:0;width:49%;height:100%;z-index:1;opacity:.95}
.frx-section{margin-top:26px}.frx-section-head{display:flex;justify-content:space-between;gap:16px;align-items:end;margin-bottom:14px}.frx-section h2{margin:0;font-size:24px;letter-spacing:-.03em}.frx-status{display:inline-flex;gap:8px;align-items:center;color:var(--muted);font-size:13px;font-weight:700}
.frx-pulse{display:grid;grid-template-columns:1.35fr .65fr;gap:18px}.frx-chart-card{background:#102d3c;border-radius:8px;padding:18px;min-height:390px}.frx-chart-card h3{margin:0 0 4px;color:#fff}.frx-chart-card p{margin:0 0 10px;color:#a9bdc3;font-size:13px}.frx-chart{height:342px}
.frx-ranklist{display:grid;gap:8px}.frx-rank{display:grid;grid-template-columns:28px minmax(0,1fr) auto;gap:10px;align-items:center;padding:10px 0;border-bottom:1px solid #edf2f3;font-variant-numeric:tabular-nums}.frx-rank:last-child{border-bottom:0}.frx-num{width:24px;height:24px;border-radius:50%;display:grid;place-items:center;background:var(--ice);color:var(--muted);font-size:12px;font-weight:800}.frx-name{font-weight:750}.frx-pos{color:var(--teal);font-weight:800}.frx-neg{color:var(--coral);font-weight:800}
.frx-macro{display:grid;gap:10px}.frx-macro div{padding-left:14px;border-left:3px solid var(--teal);color:#31505d}.frx-insight{display:flex;gap:12px;align-items:flex-start;background:var(--ice);border:1px solid var(--line);border-radius:8px;padding:16px;margin-top:14px}.frx-insight strong{display:block;margin-bottom:3px}
@media (max-width:900px){.frx-hero{grid-template-columns:1fr;padding:38px 28px;min-height:500px}.frx-hero-art{width:110%;opacity:.42}.frx-pulse{grid-template-columns:1fr}.frx-chart-card{min-height:340px}}
@media (max-width:520px){.frx-hero{padding:30px 20px;min-height:470px}.frx-title{font-size:38px}.frx-lede{font-size:15px}.frx-chart-card{padding:14px}.frx-chart{height:320px}.frx-section-head{display:block}.frx-status{margin-top:8px}}
`}</style>

      <section className="frx-hero">
        <HeroArt />
        <div className="frx-copy">
          <div className="frx-kicker"><Sparkles size={15} /> Institutional allocation, local data</div>
          <h1 className="frx-title">Global allocation,<br /><em>in focus.</em></h1>
          <p className="frx-lede">Translate verified market snapshots into diversified multi-asset weights, risk contributions, and scenario-aware portfolio research—without hidden assumptions.</p>
          <div className="frx-actions">
            <button className="btn" onClick={() => go('Build')}>Build portfolio <ArrowRight size={17} /></button>
            <button className="secondary frx-ghost" onClick={() => go('Workspace')}>Open workspace</button>
          </div>
        </div>
      </section>

      <section className="frx-section">
        <div className="frx-section-head">
          <div>
            <h2>Market pulse</h2>
            <div className="frx-status">
              {market ? <><CheckCircle2 size={16} /> {market.meta?.mode==='demo'?'Synthetic snapshot':'Private market snapshot'} · {market.meta?.mode || 'demo'} · {market.meta?.asof || 'date unavailable'}</> : <><Loader2 className="frx-spin" size={16} /> Waiting for local market data</>}
            </div>
          </div>
          {market?.meta?.source && <span className="muted">Source: {market.meta.mode==='demo'?'Synthetic simulation':market.meta.source}</span>}
        </div>

        {!market && (
          <div className="error"><CircleAlert size={18} /><div><strong>Market data unavailable.</strong><div className="muted">Loading or offline. No prices, performance, or source status are fabricated.</div></div></div>
        )}

        {market && !rows.length && (
          <div className="notice"><Activity size={18} /><div>The connected snapshot does not include a complete 14-asset recent-month return vector.</div></div>
        )}

        {market && rows.length > 0 && (
          <div className="frx-pulse">
            <div className="frx-chart-card">
              <h3>Recent month performance</h3>
              <p>Ranked simple returns in {market.meta?.currency || 'base currency'}; zero line centered on observed range.</p>
              <ReactECharts key={market.meta?.hash || 'pulse'} option={option} opts={{ renderer: 'svg' }} style={{ height: 342 }} className="frx-chart" />
            </div>

            <div className="panel">
              <span className="label">Ranked asset moves</span>
              <div className="frx-ranklist">
                {rows.slice(0, 8).map((r, i) => (
                  <div className="frx-rank" key={r.id}>
                    <span className="frx-num">{i + 1}</span>
                    <span className="frx-name">{r.name}</span>
                    <span className={r.value >= 0 ? 'frx-pos' : 'frx-neg'}>{pct(r.value)}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </section>

      <section className="grid2 frx-section">
        <div className="panel">
          <span className="label">Macro context</span>
          {market?.macro?.length ? (
            <div className="frx-macro">{market.macro.map((m, i) => <div key={i}>{m}</div>)}</div>
          ) : (
            <p className="muted">Macro indicators are omitted in offline simulations.</p>
          )}
          {market?.meta?.notes?.map((n, i) => <p className="muted" key={`n${i}`}>{n}</p>)}
        </div>
        <div className="panel">
          <span className="label">Desk insight</span>
          {leader && laggard ? (
            <div className="frx-insight">
              <MapPin size={19} color="#007e73" />
              <div>
                <strong>{leader.name} leads the latest month at {pct(leader.value)}.</strong>
                <span className="muted">{laggard.name} trails at {pct(laggard.value)}. Use this as a starting point for diversification review, not as a return forecast.</span>
              </div>
            </div>
          ) : <p className="muted">Insight will appear once recent returns are available.</p>}
          <div className="row" style={{ marginTop: 18 }}>
            <button className="btn" onClick={() => go('Methodology')}>Review methodology</button>
            <button className="secondary" onClick={() => go('Saved')}>View saved work</button>
          </div>
        </div>
      </section>
    </div>
  );
}
