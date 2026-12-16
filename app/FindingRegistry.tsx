'use client'
import {useEffect,useState} from 'react'
import {Button} from './ui'

type Request=(path:string,body?:object)=>Promise<any>
type Finding={id:number,run_id:number,status:string,data:any}

export default function FindingRegistry({request,runs,open}:{request:Request,runs:{id:number,data:any}[],open:(id:number)=>void}){
 const [rows,setRows]=useState<Finding[]>([]),[query,setQuery]=useState(''),[severity,setSeverity]=useState('')
 const [error,fail]=useState(''),[busy,wait]=useState(false),[offset,setOffset]=useState(0),[total,setTotal]=useState(0)
 async function load(){
  const params=new URLSearchParams({search:query,offset:String(offset),limit:'25'})
  if(severity)params.set('severity',severity)
  try{const result=await request('findings?'+params);setRows(result.items);setTotal(result.total)}
  catch(e){fail((e as Error).message)}
 }
 useEffect(()=>{load()},[query,severity,offset])
 async function action(path:string,body:object){
  wait(true);fail('')
  try{await request(path,body);await load()}catch(e){fail((e as Error).message)}finally{wait(false)}
 }
 const eligible=runs.filter(r=>r.data.result.delta>0)
 return <article><h3>Evidence-backed findings</h3><p>Severity is based on excess score under the recorded test conditions. Acknowledgement does not verify a fix.</p>
 <label>Search findings<input value={query} onChange={e=>{setQuery(e.target.value);setOffset(0)}}/></label>
 <label>Severity<select value={severity} onChange={e=>{setSeverity(e.target.value);setOffset(0)}}><option value="">All</option><option>High</option><option>Medium</option></select></label>
 {error&&<p role="alert">{error}</p>}{!rows.length&&<p>No matching findings.</p>}
 {rows.map(f=><article key={f.id}><h4>#{f.id} · {f.data.title} · {f.data.severity}</h4>
 <p>{f.data.config.subnet} · {f.status} · Assessment #{f.run_id}</p>
 <p>{f.data.confidence}. {f.data.criterion}</p>
 <p>Expected {f.data.expected}, observed {f.data.observed}. {f.data.recommendation}</p>
 <Button variant="soft" onClick={()=>open(f.run_id)}>Inspect evidence</Button>
 <label>Status<select disabled={busy} value={f.status} onChange={e=>action('findings/'+f.id+'/status',{status:e.target.value})}>
 {['open','acknowledged','dismissed'].map(s=><option key={s}>{s}</option>)}</select></label></article>)}
 <div className="actions"><Button variant="soft" disabled={!offset} onClick={()=>setOffset(Math.max(0,offset-25))}>Previous</Button>
 <span>{total} findings</span><Button variant="soft" disabled={offset+25>=total} onClick={()=>setOffset(offset+25)}>Next</Button></div>
 {!!eligible.length&&<details><summary>Recover findings from older assessments</summary>
 {eligible.map(r=><button disabled={busy} key={r.id} onClick={()=>action('findings/from-run/'+r.id,{})}>Check assessment #{r.id}</button>)}</details>}
 </article>
}
