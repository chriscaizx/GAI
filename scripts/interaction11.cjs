const {chromium}=require('playwright'),assert=require('node:assert')
async function historyChecks(p,z){
 const root=p.locator('.his-root')
 const btn=k=>root.getByRole('button',{name:k,exact:true})
 for(const [key,title] of [['simulation','Current Allocation Historical Simulation'],['walk','Walk-forward']]){
  await btn(title).click()
  for(const k of ['1Y','3Y','5Y','10Y','Max']){
   const d=z.history[key][k]
   if(!d){assert(await btn(k).isDisabled());continue}
   await btn(k).click()
   const h=await root.locator('h3').first().innerText()
   assert(h.includes(d.dates[0])&&h.includes(d.dates.at(-1)))
   const rows=await root.locator('tbody tr').evaluateAll(rs=>rs.map(r=>Array.from(r.cells,c=>c.innerText)))
   for(const [i,s] of d.series.entries()){
    if(!s)continue
    for(const [j,field] of ['nav','cumulative','cagr','vol','dd','sharpe','calmar'].entries()){
     const val=field==='nav'?s.nav.at(-1):s[field]
     const display=val==null?'—':j>=1&&j<=4?(100*val).toFixed(2)+'%':val.toFixed(2)
     if(rows[j][i+1]!==display)throw Error('metric mismatch '+k+' '+field+' '+i)
    }
   }
   assert.equal(await root.locator('.his-chart svg').count(),2)
   if(k==='Max'){
    await p.waitForTimeout(1300)
    for(const [j,field] of ['nav','draw'].entries()){
     const svg=root.locator('.his-chart svg').nth(j)
     for(const [i,color] of ['#ff8a3d','#3ddad7','#7db4ff'].entries()){
      if(!d.series[i])continue
      const points=await svg.locator('path[stroke="'+color+'"]').evaluateAll(ps=>ps.map(p=>p.getAttribute('d')).sort((a,b)=>b.length-a.length)[0])
      const y=Array.from(points.matchAll(/[ML][-0-9.]+[ ,]([-0-9.]+)/g),m=>Number(m[1]))
      const a=d.series[i][field]
      assert.equal(y.length,a.length)
      const lo=a.indexOf(Math.min(...a)),hi=a.indexOf(Math.max(...a))
      if(hi===lo)continue
      assert(y[hi]<y[lo])
      const slope=(y[hi]-y[lo])/(a[hi]-a[lo])
      assert(a.every((v,n)=>Math.abs(y[n]-y[lo]-slope*(v-a[lo]))<.3),'SVG mismatch '+field+' '+i)
     }
    }
   }
  }
  console.log(z.meta.mode,key,Object.keys(z.history[key]),'metrics and dates match')
 }
}
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 for(const port of [8765,8766]){
 const p=await b.newPage({viewport:{width:1440,height:950}})
 p.setDefaultTimeout(12500)
 const errors=[];p.on('pageerror',e=>errors.push(e.message))
 const click=t=>p.getByRole('button',{name:t,exact:true}).filter({visible:true}).first().click()
 const snap=async n=>{if(port===8765){await p.waitForTimeout(1350);await p.screenshot({path:'runtime/v11'+n+'.png',fullPage:true})}}
 const base='http://127.0.0.1:'+port
 const data=p.waitForResponse(r=>r.url().includes('/api/market?'))
 await p.goto(base);const book=await (await data).json();await p.locator('.pulse-row').first().waitFor()
 for(const k of ['1W','1M','6M','1Y']){
  await click(k)
  const actual=await p.locator('.pulse-row').allInnerTexts()
  assert.equal(actual.length,14)
  for(const [i,a] of book.periods[k].entries()){
   const row=actual.find(x=>x.includes(book.meta.registry[i].name))
   if(!row||!(a.value==null?row.includes('No data'):row.includes((100*a.value).toFixed(2)+'%')))throw Error('pulse mismatch')
  }
 }
 await snap('home')
 await p.getByLabel('Filter asset class').selectOption('Equity')
 assert.equal(await p.locator('.pulse-row').count(),7)
 await click('Sort: Return')
 await click('Build')
 const country=p.locator('select').first()
 await country.selectOption('CN');await country.selectOption('US');await country.selectOption('GB')
 await p.getByText('Goal-aware',{exact:true}).first().click()
 await p.getByRole('button',{name:'1 year',exact:true}).click()
 const result=p.waitForResponse(r=>r.url().endsWith('/api/preview')&&r.request().postDataJSON().capital===76543.21)
 await p.locator('input[type=number]').first().fill('76543.21')
 const z=await (await result).json()
 assert(z.p.country==='GB'&&z.p.method==='goal'&&z.p.horizon===1)
 await p.getByRole('button',{name:/Review run/}).waitFor()
 await snap('build')
 await p.getByRole('button',{name:/Review run/}).click()
 await p.getByText(/Short horizon/).first().waitFor()
 await snap('summary');await click('Analytics')
 await historyChecks(p,z)
 await snap('history')
 await p.setViewportSize({width:360,height:820})
 await snap('mobile');await historyChecks(p,z)
 assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
 if(port===8766)assert(await p.getByRole('button',{name:'Generate research'}).isDisabled())
 assert(!errors.length);await p.close()
 }
 console.log('PASS market controls, window calculations, mobile, private gate')
 }finally{await b.close()}
})().catch(e=>{console.error(e.message.slice(0,180),e.stack.split('\n').filter(x=>x.includes('interaction11')).map(x=>x.split('interaction11').at(-1)));process.exitCode=1})
