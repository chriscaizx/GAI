import {fiveAssetTotals} from './fiveAssetTotals';

const colors = ['#147d76','#3e75a0','#a46e28','#6b65a1','#657484'];
const pct = (weight: number) => `${(weight*100).toFixed(1)}%`;

export function FiveAssetAllocation({portfolio,embedded=false}: {portfolio:any;embedded?:boolean}) {
  const classes=fiveAssetTotals(portfolio.rows);
  const money = new Intl.NumberFormat('en-US',{style:'currency',currency:portfolio.currency});
  let end=0;
  const segments=classes.map((entry,index)=>{
    const start=end;
    end+=Math.max(0,entry.weight)*100;
    return `${colors[index]} ${start}% ${end}%`;
  });
  return <section className={embedded?undefined:"panel"}>
    {!embedded&&<h2>Recommended Portfolio</h2>}
    <p>Implemented portfolio by asset class and strategic reference.</p>
    <div style={{display:'flex',alignItems:'center',gap:'1rem',flexWrap:'wrap'}}>
      <div aria-hidden="true" style={{
        background:`conic-gradient(${segments.join(',')})`,
        width:144,height:144,borderRadius:'50%',flex:'0 0 auto',
        mask:'radial-gradient(transparent 53%, black 54%)'
      }}/>
      <div style={{minWidth:0, flex:'1 1 220px'}}>
        {classes.map((entry,index)=><p key={entry.name}>
          <span aria-hidden="true" style={{color:colors[index]}}>● </span>
          <b>{entry.name}</b> · {pct(entry.weight)} · {money.format(entry.amount)}
          <small> · Strategic {pct(entry.strategic)}</small>
        </p>)}
      </div>
    </div>
  </section>;
}
