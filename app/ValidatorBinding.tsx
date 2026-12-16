'use client'
import {useEffect,useState} from 'react'
import {Button} from './ui'
type Request=(path:string,body?:object)=>Promise<any>
type Binding={version:string,label:string,digest:string,validated:string|null,current:boolean}

export default function ValidatorBinding({request,network,netuid,open,changed}:{request:Request,network:string,netuid:number,open:()=>void,changed:()=>Promise<void>}){
 const [rows,setRows]=useState<Binding[]>([]),[version,setVersion]=useState('Local simulation v1')
 const [error,fail]=useState(''),[busy,wait]=useState(false)
 const path='subnets/'+network+'/'+netuid+'/validators'
 const refresh=async()=>setRows(await request(path))
 useEffect(()=>{refresh().catch(e=>fail(e.message))},[network,netuid])
 async function action(route:string,v:string){
  wait(true);fail('')
  try{await request(route,{version:v});await refresh();await changed()}catch(e){fail((e as Error).message)}finally{wait(false)}
 }
 return <section><h4>Scoring adapter</h4>
 <p>Bind a bundled scoring adapter to this subnet. Assessments use controlled local inputs and keep the chain snapshot as context.</p>
 <label>Version<select value={version} onChange={e=>setVersion(e.target.value)}>
 <option>Local simulation v1</option><option>Quality cap v2</option><option>Trusted scorer v1</option><option>Trusted scorer v2</option></select></label>
 <Button variant="soft" disabled={busy||rows.some(r=>r.version===version)} onClick={()=>action(path,version)}>Register binding</Button>
 {rows.map(r=><p key={r.version}>{r.label} · {r.version} · {!r.current?'Release changed':r.validated?'Local evaluation ready':'Validation required'}
 <br/><code>{r.digest.slice(0,12)}</code> {!r.current?<button disabled={busy} onClick={()=>action(path+'/repin',r.version)}>Pin current release</button>:r.validated?<button onClick={open}>Open ForgeLab →</button>:
 <button disabled={busy} onClick={()=>action(path+'/validate',r.version)}>Validate adapter</button>}</p>)}
 {error&&<p role="alert">{error}</p>}</section>
}
