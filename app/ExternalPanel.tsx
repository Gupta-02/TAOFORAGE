'use client'
import {useEffect,useState} from 'react'
import {Button} from './ui'
type Request=(path:string,body?:object)=>Promise<any>
export default function ExternalPanel({request}:{request:Request}){
 const [images,setImages]=useState<any[]>([]),[jobs,setJobs]=useState<any[]>([]),[selected,setSelected]=useState(''),[error,setError]=useState(''),[busy,setBusy]=useState(false)
 const refresh=()=>request('offline-evaluations').then(setJobs).catch((e:Error)=>setError(e.message))
 useEffect(()=>{request('external-adapters').then((rows:any[])=>{setImages(rows);setSelected(rows[0]?.sha256||'')}).catch((e:Error)=>setError(e.message));void refresh()},[])
 useEffect(()=>{if(!jobs.some(j=>['Queued','Running'].includes(j.status)))return;const timer=setInterval(refresh,2000);return ()=>clearInterval(timer)},[jobs])
 async function action(path:string,body:object){setBusy(true);setError('');try{await request(path,body);await refresh()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <article><h3>Isolated validator scoring</h3><p>Operator approved image versions run in the isolated worker.</p>
 {images.length===0?<p>No approved images configured.</p>:<><label>Image version<select value={selected} onChange={e=>setSelected(e.target.value)}>{images.map(row=><option key={row.sha256} value={row.sha256}>{row.manifest.name} · {row.manifest.version}</option>)}</select></label>
 <Button variant="soft" disabled={busy} onClick={()=>action('external-adapters/pin',{sha256:selected})}>Pin version</Button>
 <form onSubmit={e=>{e.preventDefault();const form=Object.fromEntries(new FormData(e.currentTarget));void action('offline-evaluations',{request_id:crypto.randomUUID(),sha256:selected,observations:[{miner:0,expected_query:form.expected_query,answered_query:form.answered_query,quality:Number(form.quality),submitted_metric:Number(form.submitted_metric)}]})}}>
 <label>Expected query<input name="expected_query" required maxLength={256}/></label><label>Answered query<input name="answered_query" required maxLength={256}/></label>
 <label>Quality<input name="quality" type="number" min={0} max={100} required/></label><label>Metric<input name="submitted_metric" type="number" min={-1000} max={1000} required/></label>
 <Button disabled={busy}>Queue scoring</Button></form></>}
 {error&&<p role="alert">{error}</p>}{jobs.length===0&&<p>No offline evaluations yet.</p>}
 {jobs.map(job=><details key={job.id}><summary>{job.specification.manifest.name} · {job.specification.manifest.version} · {job.status}</summary><p>Input digest {job.fingerprint} · {new Date(job.created).toLocaleString()}</p><pre>{JSON.stringify(job.result,null,2)}</pre>
 {job.status==='Completed'&&<Button variant="soft" disabled={busy} onClick={()=>action('offline-evaluations/'+job.id+'/replay',{request_id:crypto.randomUUID()})}>Replay version</Button>}
 {['Queued','Running'].includes(job.status)&&<Button variant="soft" disabled={busy} onClick={()=>action('offline-evaluations/'+job.id+'/cancel',{})}>Cancel</Button>}</details>)}</article>
}
