export function fiveAssetTotals(rows: {id:string; implemented:number; implementationAmount:number; strategic:number}[]) {
  const out = ["Equity", "Government Bonds", "Gold", "Commodities", "Cash"].map(name => ({name, weight:0, amount:0, strategic:0}));
  const eq = new Set(["US","CN","GB","EU","JP","DM","EM"]);
  const gov = new Set(["UST","GOV"]);
  for (const r of rows) {
    const i = eq.has(r.id) ? 0 : gov.has(r.id) ? 1 : r.id === "GOLD" ? 2 : r.id === "CMD" ? 3 : r.id === "CASH" ? 4 : -1;
    if (i < 0) continue;
    out[i].weight += r.implemented;
    out[i].amount += r.implementationAmount;
    out[i].strategic += r.strategic;
  }
  return out;
}
