export const shared = (import.meta as any).env.VITE_PUBLIC_GAI === '1'
if(shared){
  const native=window.fetch.bind(window)
  const session=sessionStorage.getItem('study.session')||crypto.randomUUID()
  sessionStorage.setItem('study.session',session)
  window.fetch=(url,init)=>typeof url==='string'&&url.startsWith('/api/')?
    native(url,{...init,headers:{...init?.headers,'X-Study':session}}):native(url,init)
}
