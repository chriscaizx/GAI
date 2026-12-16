import {useCallback,useEffect,useRef,useState} from 'react';

type Stage='LANDING'|'MANDATE'|'RESEARCH'|'RESULT';
type Run={id:string;status:string;[k:string]:any};
const K='journey.run';

export function useJourney(){
  const [stage,setStage]=useState<Stage>('LANDING');
  const [run,setRun]=useState<Run|null>(null);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState<string|null>(null);
  const idRef=useRef<string|null>(null);
  const opsRef=useRef(0);
  const aliveRef=useRef(false);
  const busyRef=useRef(false);
  const timerRef=useRef<any>(null);

  const clearTimer=()=>{if(timerRef.current!=null){clearTimeout(timerRef.current);timerRef.current=null;}};

  const parse=async(r:Response)=>{
    let j:any=null;
    try{j=await r.json();}catch{j=null;}
    if(!r.ok)throw new Error((j&&((typeof j.detail==='string'?j.detail:null)||j.error||j.message))||`HTTP ${r.status}`);
    return j;
  };

  const fetchRun=useCallback(async(mode:'open'|'cancel'|'resume',id:string)=>{
    const my=++opsRef.current;
    setBusy(true);busyRef.current=true;setError(null);
    try{
      const url=`/api/research/runs/${encodeURIComponent(id)}`+(mode==='open'?'':`/${mode}`);
      const r=await fetch(url,{method:mode==='open'?'GET':'POST',...(mode==='open'?{}:{headers:{'Content-Type':'application/json'},body:'{}'})});
      const data=await parse(r);
      if(!aliveRef.current||my!==opsRef.current)return null;
      if(data?.id!==id||!data.status)throw Error('Invalid study');const nr:Run=data;
      idRef.current=nr.id;setRun(nr);
      if(mode!=='cancel'){
        setStage(nr.status==='VERIFIED'?'RESULT':'RESEARCH');
      }else{
        setStage('RESEARCH');
      }
      try{sessionStorage.setItem(K,nr.id);}catch{}
      return nr;
    }catch(e:any){
      if(my===opsRef.current&&aliveRef.current)setError(e?.message||'Request failed');
      return null;
    }finally{
      if(my===opsRef.current&&aliveRef.current){setBusy(false);busyRef.current=false;}
    }
  },[]);

  const begin=useCallback(()=>{opsRef.current++;clearTimer();busyRef.current=false;setBusy(false);setRun(null);sessionStorage.removeItem(K);setError(null);setStage('MANDATE');},[]);

  const home=useCallback(()=>{opsRef.current++;clearTimer();setBusy(false);busyRef.current=false;setError(null);setRun(null);idRef.current=null;try{sessionStorage.removeItem(K);}catch{}setStage('LANDING');},[]);

  const back=useCallback(()=>{
    if(busyRef.current)return;
    setError(null);
    setStage(s=>{
      if(s==='RESULT'||s==='RESEARCH'){clearTimer();setRun(null);idRef.current=null;try{sessionStorage.removeItem(K);}catch{}return 'MANDATE';}
      if(s==='MANDATE')return 'LANDING';
      return s;
    });
  },[]);

  const submit=useCallback(async(p:any)=>{
    if(busyRef.current)return;
    const my=++opsRef.current;
    setBusy(true);busyRef.current=true;setError(null);
    try{
      const r=await fetch('/api/research/runs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(p)});
      const data=await parse(r);
      if(!aliveRef.current||my!==opsRef.current)return;
      if(!data||!data.id)throw new Error('Invalid response');
      const nr:Run={...data};idRef.current=nr.id;setRun(nr);
      try{sessionStorage.setItem(K,nr.id);}catch{}
      setStage(nr.status==='VERIFIED'?'RESULT':'RESEARCH');
    }catch(e:any){
      if(my===opsRef.current&&aliveRef.current)setError(e?.message||'Submit failed');
    }finally{
      if(my===opsRef.current&&aliveRef.current){setBusy(false);busyRef.current=false;}
    }
  },[]);

  const open=useCallback((id:string)=>{
    if(!id||busyRef.current)return;
    fetchRun('open',id);
  },[fetchRun]);
  const cancel=useCallback(()=>{const id=idRef.current;if(!id||busyRef.current)return;fetchRun('cancel',id);},[fetchRun]);
  const resume=useCallback(()=>{const id=idRef.current;if(!id||busyRef.current)return;fetchRun('resume',id);},[fetchRun]);

  // restore
  useEffect(()=>{
    aliveRef.current=true;
    let id:string|null=null;
    try{id=sessionStorage.getItem(K);}catch{}
    if(id){idRef.current=id;fetchRun('open',id);}
    return()=>{aliveRef.current=false;clearTimer();opsRef.current++;};
    // eslint-disable-next-line react-hooks/exhaustive-deps
  },[]);

  // poll
  useEffect(()=>{
    clearTimer();
    if(!aliveRef.current)return;
    if(stage==='RESEARCH'&&run&&run.status==='RUNNING'&&run.id&&!busy){
      const id=run.id;
      timerRef.current=setTimeout(()=>{if(aliveRef.current&&idRef.current===id)fetchRun('open',id);},2000);
    }
    return()=>{clearTimer();};
  },[stage,run,run?.id,run?.status,busy,fetchRun]);

  return {stage,run,busy,error,begin,home,submit,open,cancel,resume,back};
}
