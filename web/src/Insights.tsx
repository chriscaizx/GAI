export function Insights({ z }: { z: any }) {
  if (!z || !z.strategic) return null;

  const p = z.p?.method || "strategic";
  const rows = Array.isArray(z.meta?.names) ? z.meta.names : [];
  const sw = Array.isArray(z.strategic.weights) ? z.strategic.weights : [];
  const gw = Array.isArray(z.goal?.weights) ? z.goal.weights : [];
  const rw = Array.isArray(z.result?.weights) ? z.result.weights : [];
  const rat = Array.isArray(z.rationale) ? z.rationale : [];
  const reg = Array.isArray(z.meta?.registry) ? z.meta.registry : [];
  const held = new Set(rw.map((_: any, i: number) => i).filter((i: number) => Number(rw[i]) > 0));

  const pct = (v: any) => (Number.isFinite(Number(v)) ? `${(Number(v) * 100).toFixed(1)}%` : "—");
  const pp = (a: any, b: any) =>
    Number.isFinite(Number(a)) && Number.isFinite(Number(b))
      ? `${((Number(a) - Number(b)) * 100).toFixed(1)} pp`
      : "—";
  const num = (v: any, d = 2) => (Number.isFinite(Number(v)) ? Number(v).toFixed(d) : "—");

  const Card = ({ title, o, active }: any) => (
    <section className={`card ${active ? "on" : ""}`}>
      <h3>{title}</h3>
      <b>{o?.name || "—"}</b>
      <dl>
        <div><dt>Est. return</dt><dd>{pct(o?.ret)}</dd></div>
        <div><dt>Vol</dt><dd>{pct(o?.vol)}</dd></div>
        <div><dt>Max DD</dt><dd>{pct(o?.dd)}</dd></div>
      </dl>

    </section>
  );

  return (
    <div className="ins">
      <style>{`.ins{font:12px/1.35 system-ui,sans-serif;color:#102d3c;margin:14px 0}.ins .grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.ins .card{border:1px solid #c9d6da;border-radius:10px;padding:8px;background:#fff;min-width:0}.ins .card.on{border-color:#007e73;box-shadow:inset 0 0 0 1px #007e73}.ins .card h3{margin:0 0 4px;color:#007e73;font-size:11px;text-transform:uppercase}.ins .card b{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ins .card dl{display:grid;grid-template-columns:repeat(3,1fr);gap:4px;margin:6px 0}.ins .card dl div{background:#f3f7f7;border-radius:6px;padding:4px}.ins .card dt{font-size:10px;color:#5b717b}.ins .card dd{margin:0;font-weight:700}.ins .card p{margin:0;font-size:11px;word-break:break-word}.why{margin:10px 0;padding:8px;background:#eef7f6;border-left:3px solid #007e73;border-radius:8px}.why li{margin:3px 0}.ins details{border:1px solid #c9d6da;border-radius:10px;padding:8px;margin-top:8px;background:#fff}.ins summary{cursor:pointer;font-weight:700;color:#007e73}.ins table{width:100%;border-collapse:collapse;margin-top:8px;font-size:11px}.ins th,.ins td{padding:5px 4px;border-bottom:1px solid #e3e9eb;text-align:right;white-space:nowrap}.ins th:first-child,.ins td:first-child{text-align:left;white-space:normal}.ins th{color:#5b717b;font-weight:600}.risk{display:grid;gap:6px}.risk article{border:1px solid #e3e9eb;border-radius:8px;padding:7px}.risk h4{margin:0 0 4px;color:#007e73}.risk p{margin:2px 0;word-break:break-word}.tag{display:inline-block;background:#eef7f6;color:#007e73;border-radius:99px;padding:1px 6px;margin-right:3px}@media(max-width:640px){.ins .grid{grid-template-columns:1fr}.ins{font-size:11px}.ins table{table-layout:fixed;min-width:0}.ins tr{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}.ins tr>*:first-child{grid-column:1/-1;font-weight:700;text-align:left}.ins tr>*{padding:5px 1px;white-space:normal;overflow-wrap:anywhere;font-size:10px;text-align:center;position:static}}`}</style>

      <div className="grid">
        <Card title="Strategic" o={z.strategic} active={p === "strategic"} />
        <Card title="Goal-aware" o={z.goal} active={p === "goal"} />
        <Card title="Selected" o={z.result} active />
      </div>

      <div className="why">
        <strong>Why this allocation</strong>
        <ul>{rat.slice(0, 2).map((r: string, i: number) => <li key={i}>{String(r)}</li>)}</ul>
        {rat.length > 2 && (
          <details>
            <summary>More rationale ({rat.length - 2})</summary>
            <ul>{rat.slice(2).map((r: string, i: number) => <li key={i}>{String(r)}</li>)}</ul>
          </details>
        )}
      </div>

      <details>
        <summary>Allocation weights and changes</summary>
        <div className="wrap">
          <table>
            <thead><tr><th>Name</th><th>Strategy</th><th>Goal</th><th>Change</th></tr></thead>
            <tbody>
              {rows.map((n: string, i: number) => (
                <tr key={i}>
                  <td>{n ?? `Unknown ${i}`}</td>
                  <td>{pct(sw[i])}</td>
                  <td>{pct(gw[i])}</td>
                  <td>{pp(gw[i], sw[i])}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>

      <details>
        <summary>Risk exposures (held only)</summary>
        <div className="risk">
          {reg.filter((_: any, i: number) => held.has(i)).map((x: any, i: number) => (
            <article key={x.code || i}>
              <h4>{x.name || "Unknown"} {x.code ? <span className="tag">{x.code}</span> : null}</h4>
              <p><span className="tag">{x.assetClass || "unknown class"}</span><span className="tag">{x.geo || "unknown geo"}</span></p>
              <p>Listing: {x.listingCurrency || "—"} · Economic: {x.economicCurrency || "—"} · Hedging: {x.hedging || "—"}</p>
              <p>Limitations: {x.limitations || "—"}</p>
            </article>
          ))}
        </div>
      </details>
    </div>
  );
}
