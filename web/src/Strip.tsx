export function Strip({ z }: { z: any }) {
  const r = z?.result ?? {};
  const p = z?.p ?? {};
  const pct = (v: any) => (v === null || v === undefined || Number.isNaN(+v) ? "—" : `${(+v * 100).toFixed(2)}%`);
  const money = (v: any) =>
    v === null || v === undefined || Number.isNaN(+v) ? "—" : new Intl.NumberFormat("en-US", { style: "currency", currency: z.meta.currency, maximumFractionDigits: 0 }).format(+v);
  const gap = r.ret !== undefined && p.target !== undefined && r.ret !== null && p.target !== null ? +r.ret - +p.target : null;
  const up = gap !== null && gap >= 0;
  return (
    <>
      <style>{`
.ks{width:100%;background:#fff;border:1px solid #e7edf1;border-radius:18px;overflow:hidden;margin:14px 0 18px;box-shadow:0 1px 2px rgba(16,45,60,.04)}
.kg{display:grid;grid-template-columns:repeat(4,1fr)}
.kc{padding:18px 20px;min-width:0;border-left:1px solid #e7edf1;background:linear-gradient(180deg,#fff,#fbfdfd)}
.kc:first-child{border-left:0}
.kl{font:600 11px/1.2 ui-sans-serif,systemum-ui,-apple-system,"Segoe UI",sans-serif;letter-spacing:.12em;text-transform:uppercase;color:#6c7d87;margin-bottom:10px}
.kv{font:700 clamp(24px,3vw,34px)/1 ui-serif,Georgia,"Times New Roman",serif;color:#102d3c;letter-spacing:-.03em;white-space:nowrap}
.teal{color:#007e73}.sub{display:flex;gap:8px;align-items:center;margin-top:9px;font:500 12px/1.35 ui-sans-serif,system-ui,sans-serif;color:#566873}
.pill{display:inline-flex;align-items:center;gap:4px;padding:3px 7px;border-radius:999px;background:#eef7f5;color:#007e73;font-weight:700}
.pill.bad{background:#fdf1ef;color:#a33a2a}
@media(max-width:820px){.kg{grid-template-columns:repeat(2,1fr)}.kc:nth-child(3){border-left:0}.kc{border-top:1px solid #e7edf1}.kc:nth-child(-n+2){border-top:0}}
@media(max-width:480px){.kg{grid-template-columns:1fr}.kc{border-left:0!important;border-top:1px solid #e7edf1}.kc:first-child{border-top:0}.kc{padding:15px 16px}}
`}</style>
      <section className="ks" aria-label="Portfolio result key metrics">
        <div className="kg">
          <article className="kc">
            <div className="kl">Annual estimated return</div>
            <div className="kv">{pct(r.ret)}</div>
            <div className="sub">CAGR <b className="teal">{pct(r.cagr)}</b><span>· compounded basis</span></div>
          </article>
          <article className="kc">
            <div className="kl">Annual volatility</div>
            <div className="kv">{pct(r.vol)}</div>
            <div className="sub">Sharpe <b className="teal">{r.sharpe === null || r.sharpe === undefined ? "—" : (+r.sharpe).toFixed(2)}</b><span>· risk-adjusted</span></div>
          </article>
          <article className="kc">
            <div className="kl">Maximum drawdown</div>
            <div className="kv">{pct(r.dd)}</div>
            <div className="sub"><span>Peak-to-trough decline over result period</span></div>
          </article>
          <article className="kc">
            <div className="kl">Target gap</div>
            <div className="kv">{gap === null ? "—" : <span className={up ? "teal" : ""}>{up ? "+" : ""}{pct(gap)}</span>}</div>
            <div className="sub">
              <span className={`pill ${up ? "" : "bad"}`}>
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  {up ? <><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/></> : <><polyline points="22 17 13.5 8.5 8.5 13.5 2 7"/><polyline points="16 17 22 17 22 11"/></>}
                </svg>
                {up ? "Above" : "Below"}
              </span>
              <span>target {pct(p.target)} · {money((gap||0)*p.capital)}</span>
            </div>
          </article>
        </div>
      </section>
    </>
  );
}
