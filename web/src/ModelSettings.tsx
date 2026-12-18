import {useEffect,useState} from 'react'

const assignments = [
  ['cio','Chief Economist'], ['macro','Global Macro Researcher'],
  ['assets','Multi-Asset Researcher'], ['strategist','Portfolio Strategist'],
  ['risk','Investment Risk Analyst'],
]
type Config = {provider:string; baseUrl:string; model:string; apiKey:string}
const blank = ():Config=>({provider:'',baseUrl:'',model:'',apiKey:''})
const initial = ():Config=>({...blank(),provider:'openai',baseUrl:'https://api.openai.com/v1'})

function Fields({value,change,advanced=false}:{value:Config;change:(v:Config)=>void;advanced?:boolean}){
  const set=(field:keyof Config,next:string)=>change({...value,[field]:next})
  return <div className="modelSettingFields">
    <label>API Provider<select value={value.provider} onChange={e=>change({...value,provider:e.target.value,baseUrl:e.target.value==='openai'?'https://api.openai.com/v1':e.target.value===''?'':value.baseUrl})}>
      {advanced&&<option value="">Inherit default</option>}<option value="openai">OpenAI</option><option value="compatible">OpenAI-compatible</option>
    </select></label>
    <label>API Base URL<input type="url" value={value.baseUrl} onChange={e=>set('baseUrl',e.target.value)} placeholder={advanced?'Inherit default':'https://api.openai.com/v1'} autoComplete="off"/></label>
    <label>API Key<input type="password" value={value.apiKey} onChange={e=>set('apiKey',e.target.value)} placeholder={advanced?'Inherit only on same endpoint':'Enter your API key'} autoComplete="new-password"/></label>
    <label>Model ID<input value={value.model} onChange={e=>set('model',e.target.value)} placeholder={advanced?'Inherit default':'Your enabled model ID'} autoComplete="off"/></label>
  </div>
}
export function ModelSettings({provider,onChange,openDemo}:{provider?:string;onChange:()=>Promise<void>;openDemo:(country:'CN'|'US')=>void}){
  const [defaultConfig,setDefault]=useState(initial)
  const [roles,setRoles]=useState<Record<string,Config>>({})
  const [testRole,setTestRole]=useState('default')
  const [message,setMessage]=useState('')
  const [busy,setBusy]=useState(false)
  const [active,setActive]=useState<{defaultModel?:string;assignments?:Record<string,string>}>({})
  useEffect(()=>{
    fetch('/api/model-settings').then(r=>r.ok?r.json():{}).then(setActive).catch(()=>{})
  },[])
  async function action(kind:'test'|'save'|'clear'){
    setBusy(true);setMessage('')
    try{
      const body=kind==='clear'?{}:{default:defaultConfig,roles,testRole}
      const route=kind==='save'?'':kind==='test'?'/test':'/clear'
      const res=await fetch('/api/model-settings'+route,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
      const data=await res.json()
      if(!res.ok)throw Error(typeof data.detail==='string'?data.detail:'Settings request failed')
      if(kind==='test'){setMessage('Connection verified · '+data.model);return}
      setActive(data);setDefault(initial());setRoles({});setTestRole('default')
      setMessage(kind==='save'?'Settings applied for this backend session.':'Settings cleared. Custom research is offline.')
      await onChange()
    }catch(e:any){setMessage(e.message||'Request failed')}finally{setBusy(false)}
  }
  return <section className="modelSettings" aria-label="Model settings and archived demonstrations">
    <div className="modelSettingBar"><details>
      <summary>AI Model Settings</summary>
      <div className="modelSettingPanel">
        <p>Active provider: {provider||'Offline'}{active.defaultModel&&(' · '+active.defaultModel)} · HTTPS Chat Completions only. Keys are held in backend memory until cleared or the service stops.</p>
        {assignments.filter(([key])=>active.assignments?.[key]).map(([key,label])=><p key={key}>{label} · {active.assignments?.[key]}</p>)}
        <fieldset disabled={busy}><Fields value={defaultConfig} change={setDefault}/>
        <details><summary>Advanced Model Assignment</summary>
          {assignments.map(([key,label])=><section key={key}>
            <label className="modelRole"><input type="checkbox" checked={!!roles[key]} onChange={e=>setRoles(old=>{const next={...old};if(e.target.checked)next[key]=blank();else delete next[key];return next})}/>{label}</label>
            {roles[key]&&<Fields advanced value={roles[key]} change={value=>setRoles(old=>({...old,[key]:value}))}/>}
          </section>)}
          <p>Unassigned roles inherit the default. A different API URL requires its own key.</p>
        </details>
        <div className="modelSettingActions">
          <select aria-label="Connection test role" value={testRole} onChange={e=>setTestRole(e.target.value)}><option value="default">Default model</option>{assignments.filter(([key])=>roles[key]).map(([key,label])=><option key={key} value={key}>{label}</option>)}</select>
          <button onClick={()=>action('test')}>Test Connection</button>
          <button onClick={()=>action('save')}>Save / Apply Settings</button>
          <button onClick={()=>action('clear')}>Clear Settings</button>
        </div></fieldset>
        {message&&<p role="status">{message}</p>}
      </div>
    </details>
    <div className="modelDemoLinks"><button onClick={()=>openDemo('CN')}>China demo</button><button onClick={()=>openDemo('US')}>US demo</button></div></div>
  </section>
}
