const hash=async s=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s))),b=>b.toString(16).padStart(2,'0')).join('')
const reply=(v,status=200)=>Response.json(v,{status,headers:{'Cache-Control':'private, no-store'}})
const fail=(detail,status=400)=>reply({detail},status)
export default {async fetch(req,env){
 const u=new URL(req.url), p=u.pathname, post=req.method==='POST', now=Date.now()
 const db=(s,...args)=>env.DB.prepare(s).bind(...args)
 if(p==='/bridge' && post){
   if(await hash(req.headers.get('X-Relay')||'')!=='KEY_HASH')return fail('Denied',403)
   const {answers,clean}=await req.json()
   if(clean)await db('DELETE FROM jobs WHERE created<?',now-60000).run()
   for(const [id,result] of answers)await db('UPDATE jobs SET response=? WHERE id=?',JSON.stringify(result),id).run()
   return reply((await db('SELECT id,owner,path,body FROM jobs WHERE response IS NULL AND created>? ORDER BY created LIMIT 6',now-18000).all()).results)
 }
 if(!p.startsWith('/api/'))return env.ASSETS.fetch(req)
 if(p==='/api/config'||p==='/api/refresh')return reply(PUBLIC_CONFIG)
 if(p==='/api/market' && ['US','CN','GB'].includes(u.searchParams.get('country')))return env.ASSETS.fetch(new URL('/'+u.searchParams.get('country')+'.json',u))
 if(p==='/api/runs'&&!post)return reply([])
 if(post? !/^\/api\/(preview|research\/runs(\/[a-f0-9]{32}\/(resume|cancel))?)$/.test(p)||req.headers.get('origin')!==u.origin : req.method!=='GET'||!/^\/api\/research\/runs(\/[a-f0-9]{32})?$/.test(p))return fail('Unavailable',403)
 const session=req.headers.get('X-Study')||''
 if(!/^[a-f0-9-]{36}$/.test(session))return fail('Session required',403)
 if(Number(req.headers.get('content-length')||0)>2048)return fail('Oversize')
 const body=post?await req.text():'{}'
 if(body.length>2048)return fail('Oversize')
 const owner=await hash(session), id=crypto.randomUUID()
 const added=await db('INSERT INTO jobs SELECT ?,?,?,?,?,NULL WHERE (SELECT count(*) FROM jobs WHERE created>?)<50 AND (SELECT count(*) FROM jobs WHERE owner=? AND created>?)<8',id,owner,p,body,now,now-10000,owner,now-3000).run()
 if(!added.meta.changes)return fail('Busy. Retry shortly.',429)
 for(let i=0;i<22;i++){
    await new Promise(r=>setTimeout(r, i<4?400:950))
    const row=await db('SELECT response FROM jobs WHERE id=?',id).first()
    if(row?.response){
      await db('DELETE FROM jobs WHERE id=?',id).run()
      const [status,result]=JSON.parse(row.response)
      return reply(result,status)
    }
 }
 await db('DELETE FROM jobs WHERE id=?',id).run()
 return fail('Research host offline or busy. Retry later or use Offline replay.',503)
}}
