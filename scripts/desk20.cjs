const {chromium}=require('playwright'),fs=require('fs'),assert=require('node:assert')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 const page=await b.newPage({viewport:{width:1440,height:950}})
 page.setDefaultTimeout(16000)
 const click=name=>page.getByRole('button',{name,exact:true}).filter({visible:true}).first().click()
 const mode=process.argv[2]||'offline'
 const base='http://127.0.0.1:'+(process.env.DESK_PORT||'8776')
 const errors=[]
 page.on('pageerror',e=>errors.push(e.name))
 await page.goto(base)
 await click('Build')
 if(mode==='demo'&&!process.env.RESUME_ID)await page.getByLabel(/Target annual return/).fill('2')
 if(mode==='demo'&&process.env.DESK_PORT!=='8775'){
   await page.getByRole('button',{name:/Demo/i}).first().click()
 }
 await click('AI research desk →')
 if(mode!=='offline'){
   await page.getByText('Advanced preferences',{exact:true}).first().click()
   await page.getByLabel('Cash reserve (%)').fill(mode==='demo'?'40':'10')
   if(process.env.RESUME_ID){
     await page.locator('select[aria-label="Open study"]').selectOption(process.env.RESUME_ID)
     await page.getByRole('button',{name:'Resume',exact:true}).waitFor()
   }
   const pending=page.waitForResponse(r=>r.url().endsWith(process.env.RESUME_ID?'/resume':'/research/runs')&&r.request().method()==='POST')
   await click(process.env.RESUME_ID?'Resume':'Start AI research')
   const resp=await pending
   if(!resp.ok())throw Error('POST '+resp.status())
   const first=await resp.json()
   assert.equal(first.profile.mode,mode)
   console.log(first.id,first.status)
   await page.locator('.rail20').waitFor()
   await page.reload()
   await page.locator('.rail20').waitFor()
   for(let i=0;i<400;i++){
     const r=await (await page.request.get(base+'/api/research/runs/'+first.id)).json()
     if(i%4===0||r.status!=='RUNNING')console.log(r.status,r.stage,r.calls.length,r.events.at(-1)?.message.slice(0,54))
     if(r.status!=='RUNNING'){
       if(r.status!=='VERIFIED')throw Error('run '+r.status+' '+r.error?.slice(0,100))
       assert.equal(new Set(r.calls.map(x=>x.role)).size,5)
       assert(r.tools.some(x=>x.tool==='lookup'))
       assert(r.result.portfolio.rows.some(x=>Math.abs(x.active)>1e-6))
       console.log('five roles, lookup, nonzero active allocation, review',r.result.risk.status)
       const safe={id:r.id,status:r.status,source:r.source,asof:r.asof,events:r.events,calls:r.calls,tools:r.tools,completed:r.completed,repairs:r.repairs,resultHash:r.resultHash}
       fs.writeFileSync('runtime/'+mode+'20.json',JSON.stringify(mode==='demo'?r:safe,null,2))
       break
     }
     await page.waitForTimeout(2000)
   }
 }else if(await page.getByRole('button',{name:'Offline replay'}).count())await click('Offline replay')
 await page.getByText('CIO investment outlook',{exact:true}).waitFor()
 if(mode==='offline'){
   const file=page.waitForEvent('download')
   await click('Export study JSON')
   const report=JSON.parse(fs.readFileSync(await (await file).path(),'utf8'))
   assert.deepStrictEqual(report,JSON.parse(fs.readFileSync('docs/evidence/gai20_runtime/replay.json','utf8')))
   assert.equal(await page.locator('.mat20 article').count(),report.result.ratings.length)
   for(const [i,x] of report.result.portfolio.rows.entries()){
      assert((await page.locator('.attr20 .top').nth(i).innerText()).includes((x.weight*100).toFixed(2)+'%'))
   }
   console.log('Full export and displayed target rows matched')
 }
 for(const width of [1440,390,320]){
   await page.setViewportSize({width,height:920})
   await page.locator('.mat20 summary').first().click()
   await page.locator('.attr20 summary').first().click()
   await page.waitForTimeout(350)
   const state=await page.evaluate(()=>[document.body.scrollWidth,document.querySelectorAll('.mat20 article').length,document.querySelectorAll('.attr20 article.row').length,document.querySelectorAll('.attr20 .sc').length])
   console.log(width,state)
   assert(state[0]<=width&&state[1]>=7&&state[2]===14&&state[3]===4)
   const overflow=await page.locator('.deskResearch *').evaluateAll(el=>el.filter(e=>e.clientWidth>0 && e.scrollWidth>e.clientWidth+3 && getComputedStyle(e).overflowX!=='auto').map(e=>e.tagName+'.'+e.className))
   console.log('overflow',overflow.slice(0,6))
   await page.evaluate(()=>window.scrollTo(0,0))
   await page.waitForTimeout(350)
   if(mode!=='market'&&width!==320)await page.screenshot({path:'runtime/study'+width+'.png',fullPage:true})
 }
 assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e.message.slice(0,220));process.exitCode=1})
