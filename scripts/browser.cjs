const {chromium}=require("playwright"),assert=require("node:assert")
;(async()=>{
const b=await chromium.launch({channel:"chrome",headless:true})
try{
 const p=await b.newPage({viewport:{width:1440,height:950},reducedMotion:'reduce'})
 p.setDefaultTimeout(5800)
 const errors=[];p.on('pageerror',e=>{errors.push(e.message);console.log(e.stack)})
 const click=t=>p.getByRole('button',{name:t,exact:true}).filter({visible:true}).first().click()
 const snap=async n=>{await p.waitForTimeout(1100);assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));console.log(n,await p.evaluate(()=>[innerWidth,document.documentElement.scrollWidth,document.querySelectorAll("svg,canvas").length]));await p.screenshot({path:'runtime/'+n+'.png'})}
 await p.goto('http://127.0.0.1:8765')
 await p.getByText(/Synthetic snapshot/).first().waitFor({timeout:20000});await snap('home')
 await click('Methodology');await p.getByText(/Recorded DeepSeek study/).click()
 await p.getByText(/Lowest preset outcome/).first().waitFor()
 await click('Overview');await click('Build portfolio');await snap('build')
 await p.locator('select').first().selectOption('CN')
 await p.getByText('Aggressive',{exact:true}).first().click()
 await p.locator('input[type=number]').first().fill("123456.78")
 await p.waitForTimeout(1200)
 await p.getByRole('button',{name:/Review run/}).click()
 await p.evaluate(()=>window.scrollTo(0,0));await snap('results')
 for(const t of ['Analytics','Compare','Stress']){await click(t);await snap(t)}
 const us=p.getByLabel('US shock percent',{exact:true})
 const before=await p.locator('.ch-loss').first().innerText()
 await us.fill('-50');await p.waitForTimeout(240)
 assert.notEqual(await p.locator('.ch-loss').first().innerText(),before)
 await click('Generate research');await p.getByText(/Status: BLOCKED/).first().waitFor()
 await click('Edit inputs');await p.getByText('Conservative',{exact:true}).first().click()
 await p.getByRole('button',{name:/Review run/}).click()
 await click('Generate research');await p.getByText(/Status: COMPLETED/).first().waitFor()
 await snap('agents')
 const file=p.waitForEvent('download');await click('Export JSON');const download=await file
 const study=JSON.parse(require('node:fs').readFileSync(await download.path(),'utf8'))
 assert.equal(study.z.p.capital,123456.78);assert.equal(study.z.p.country,'CN');assert.equal(Object.keys(study.reports).length,4)
 await click('Saved');await p.getByText(study.id,{exact:false}).first().waitFor()
 await click('Workspace')
 for(const width of [1024,390,360]){
 await p.setViewportSize({width,height:880})
 for(const name of ['Summary','Analytics','Stress']){await click(name);await snap(name+width)}
 }
 await click('Edit inputs');await snap('smallbuild')
 await p.route('**/api/preview',route=>route.abort())
 await p.locator('input[type=number]').first().fill('5000')
 await p.waitForTimeout(950)
 assert(await p.getByText(/failed to fetch/i).count())
 assert(!errors.length);console.log('PASS interaction, local research, failure state')
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
