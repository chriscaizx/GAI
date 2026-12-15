const { chromium } = require("playwright")
const assert = require("node:assert")
const fs = require("node:fs")
;(async()=>{
 const b=await chromium.launch({channel:"chrome",headless:true})
 const issues=[]
 fs.mkdirSync("runtime",{recursive:true})
 try {
 const p=await b.newPage({viewport:{width:360,height:800},locale:"zh-CN"})
 p.on("pageerror",e=>{issues.push(e.message);console.log(e.stack)})
 const click=t=>p.getByRole('button',{name:t,exact:true}).filter({visible:true}).first().click()
 await p.goto('http://127.0.0.1:8765')
 await p.getByText(/Synthetic snapshot/).first().waitFor()
 const snap=async name=>{
 await p.evaluate(()=>window.scrollTo(0,0));await p.waitForTimeout(1100)
 const problems=await p.evaluate(()=>{
 const result=[]
 if (document.charset!=='UTF-8'||/[\uFFFD\u00C3\u00C2]|â€/.test(document.body.innerText))result.push("encoding")
 for(const e of document.querySelectorAll('body,main,nav,button,span,dd,dt,div,h1,h2,h3,small,b,p')){
 if(e.offsetWidth>0 && e.clientWidth>0 && e.scrollWidth>e.clientWidth+3 && !e.closest('.frx-hero-art')) result.push([e.className||e.tagName,e.clientWidth,e.scrollWidth])
 }
 for(const svg of document.querySelectorAll('.echarts-for-react svg')){
 const r=svg.getBoundingClientRect()
 const items=Array.from(svg.querySelectorAll('text')).filter(e=>e.getBoundingClientRect().width&& !e.closest('[clip-path]'))
 for(const [i,t] of items.entries()){
 const a=t.getBoundingClientRect()
 if(a.left<r.left-3||a.right>r.right+3||a.bottom>r.bottom+3||a.top<r.top-3)result.push(['clipped',t.textContent])
 for(const v of items.slice(i+1)){
 const q=v.getBoundingClientRect()
 if(Math.min(a.right,q.right)-Math.max(a.left,q.left)>2 && Math.min(a.bottom,q.bottom)-Math.max(a.top,q.top)>2)result.push(['overlap',t.textContent,v.textContent])
 }
 }
 }
 return result
 })
 console.log(name,JSON.stringify(problems.slice(0,8)))
 if(problems.length)issues.push(name)
 await p.screenshot({path:'runtime/'+name+'.png',fullPage:true})
 }
 for(const width of [320,960,360]){
 await p.setViewportSize({width,height:800})
 await click('Overview'); await snap('fixHome'+width)
 await click('Build');await snap('fixBuild'+width)
 }
 await click('Methodology');await p.getByText(/Recorded DeepSeek study/).click();await snap('fixMethod')
 await click('Build')
 await p.locator('input[type=number]').first().fill('9999999999.99')
 await p.waitForTimeout(850)
 await click('Workspace')
 for(const w of [360,960,1440,320,768,1100]){
 await p.setViewportSize({width:w,height:800})
 for(const t of ['Summary','Analytics','Compare','Stress']){await click(t);await snap('fix'+w+t)}
 }
 await p.setViewportSize({width:360,height:800})
 await click('Summary');await click('Amount')
 await click('Generate research');await p.getByText(/Status: COMPLETED/).first().waitFor()
 await snap('fixResearch')
 await click('Saved');await snap('fixSaved')
 assert.deepEqual(issues,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
