'use client'

import { useState } from 'react'
import { Button } from './ui'

type Request = (path:string,body?:object)=>Promise<any>
type Neuron = {
 uid:number
 hotkey:string
 coldkey:string
 validator_permit:boolean
 rank:number|null
 trust:number|null
 consensus:number|null
 incentive:number|null
 dividends:number|null
 tao_stake?:{raw:string,unit:string}|null
 emission?:{raw:string,unit:string}|null
}
type Graph = { source:string; status:string; network:string; netuid:number; block_number:number; observed_at:string; neurons:Neuron[] }

export default function ChainMetagraph({request,network,netuid,publicView}:{
 request:Request; network:string; netuid:number; publicView:boolean
}){
 const [graph,setGraph]=useState<Graph>()
 const [saved,setSaved]=useState<{id:number,block_number:number}[]>([])
 const [selection,setSelection]=useState(0)
 const [error,setError]=useState('')
 const [busy,setBusy]=useState(false)
 const [query,setQuery]=useState('')
 const [role,setRole]=useState('all')
 const [sort,setSort]=useState<'uid'|'incentive'>('uid')
 const [count,setCount]=useState(25)
 const [comparison,setComparison]=useState<any>()
 const base='chain/'+network+'/subnets/'+netuid

 async function load(action:'live'|'save'|'saved'|'list'){
  setBusy(true)
  setError('')
  try{
   if(action==='save'){
    const item=await request(base+'/snapshots',{})
    setGraph(item.snapshot)
    setSaved(await request(base+'/snapshots'))
    setSelection(item.id)
   }else if(action==='list'){
    const history=await request(base+'/snapshots')
    setSaved(history)
    setSelection(history[0]?.id??0)
   }else{
    setGraph(await request(action==='saved'?'chain/snapshots/'+selection:base+'/metagraph'))
   }
  }catch(error){setError((error as Error).message)}
  finally{setBusy(false)}
 }

 function exportSnapshot(){
  const url=URL.createObjectURL(new Blob([JSON.stringify(graph,null,2)],{type:'application/json'}))
  const link=document.createElement('a')
  link.href=url
  link.download='metagraph-'+network+'-'+netuid+'-'+graph?.block_number+'.json'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
 }

 const filtered=(graph?.neurons??[]).filter(row=>{
  const term=query.trim().toLowerCase()
  return (role==='all'||row.validator_permit===(role==='validators'))&&
   (!term||String(row.uid)===term||row.hotkey.toLowerCase().includes(term))
 })
 if(sort==='incentive')filtered.sort((a,b)=>(b.incentive??-1)-(a.incentive??-1)||a.uid-b.uid)

 return <details>
  <summary>Metagraph · SN {netuid}</summary>
  <p>Finalized chain scores and roles provide assessment context. Scoring evaluation requires an approved adapter.</p>
  <div className="actions">
   <Button variant="soft" disabled={busy} onClick={()=>load('live')}>Load finalized metagraph</Button>
   {!publicView&&<Button variant="soft" disabled={busy} onClick={()=>load('save')}>Save workspace snapshot</Button>}
   {!publicView&&<Button variant="soft" disabled={busy} onClick={()=>load('list')}>Load snapshot history</Button>}
   {graph&&<Button variant="soft" onClick={exportSnapshot}>Export JSON</Button>}
  </div>
  {saved.length>0&&<><label>Historical block<select value={selection} onChange={event=>setSelection(+event.target.value)}>
   {saved.map(item=><option key={item.id} value={item.id}>{item.block_number}</option>)}
  </select></label><Button disabled={busy||!selection} onClick={()=>load('saved')}>Open snapshot</Button></>}
  {busy&&<p role="status">Loading metagraph…</p>}
  {error&&<p role="alert">{error}</p>}
  {graph&&<>
   <p>{graph.source} · {graph.network} · {graph.status} block {graph.block_number} · {new Date(graph.observed_at).toLocaleString()}</p>
   <label>Search metagraph UID or hotkey<input value={query} onChange={e=>{setQuery(e.target.value);setCount(25)}}/></label>
   <label>Validator permit<select value={role} onChange={e=>{setRole(e.target.value);setCount(25)}}>
    <option value="all">All neurons</option><option value="validators">Has permit</option><option value="other">No permit</option>
   </select></label>
   <label>Sort metagraph<select value={sort} onChange={e=>setSort(e.target.value as 'uid'|'incentive')}>
    <option value="uid">UID</option><option value="incentive">Incentive</option>
   </select></label>
   {!filtered.length&&<p>No matching neurons.</p>}
   <ul>{filtered.slice(0,count).map(row=><li key={row.uid}>
    <b>UID {row.uid}</b> · {row.validator_permit?'Validator permit':'No validator permit'}
    <dl><dt>Hotkey</dt><dd style={{overflowWrap:'anywhere'}}>{row.hotkey}</dd>
    <dt>Coldkey</dt><dd style={{overflowWrap:'anywhere'}}>{row.coldkey}</dd>
    <dt>Rank / Trust / Consensus</dt><dd>{[row.rank,row.trust,row.consensus].map(value=>value??'Unavailable').join(' / ')}</dd>
    <dt>Incentive / Dividends</dt><dd>{[row.incentive,row.dividends].map(value=>value??'Unavailable').join(' / ')}</dd>
    <dt>TAO stake</dt><dd>{row.tao_stake?row.tao_stake.raw+' '+row.tao_stake.unit:'Unavailable'}</dd>
    <dt>Emission</dt><dd>{row.emission?row.emission.raw+' '+row.emission.unit:'Unavailable'}</dd></dl>
   </li>)}</ul>
   {count<filtered.length&&<Button variant="soft" onClick={()=>setCount(count+25)}>More neurons</Button>}
  </>}
  {!publicView&&saved.length>1&&<><Button variant="soft" disabled={busy} onClick={async()=>{
   setBusy(true);setError('')
   try{setComparison(await request('chain/snapshots/'+saved[saved.length-1].id+'/compare/'+saved[0].id))}
   catch(e){setError((e as Error).message)}finally{setBusy(false)}
  }}>Compare oldest and newest loaded snapshots</Button>
  {comparison&&<><p>Block {comparison.from_block} → {comparison.to_block} · Matching hotkeys</p>
   <pre>{JSON.stringify(comparison.changes.slice(0,25),null,2)}</pre></> }</>}
  <SubnetIntelligence request={request} network={network} netuid={netuid}/>
 </details>
}

function SubnetIntelligence({request,network,netuid}:{request:Request;network:string;netuid:number}){
 const [view,setView]=useState('hyperparameters'),[data,setData]=useState<any>()
 const [error,fail]=useState(''),[busy,wait]=useState(false)
 async function load(page=1){
  wait(true);fail('')
  try{setData(await request('chain/'+network+'/subnets/'+netuid+'/intelligence?view='+view+'&page='+page))}
  catch(e){fail((e as Error).message)}finally{wait(false)}
 }
 return <details><summary>Subnet scoring intelligence</summary>
 <label>Chain data<select value={view} onChange={e=>{setView(e.target.value);setData(undefined)}}>
  <option value="hyperparameters">Hyperparameters</option><option value="weights">Weights</option><option value="bonds">Bonds</option>
 </select></label><Button variant="soft" disabled={busy} onClick={()=>load()}>Load finalized data</Button>
 {error&&<p role="alert">{error}</p>}{data&&<><p>{data.source} · Block {data.block_number}</p><pre>{JSON.stringify(data.data,null,2)}</pre>
 {data.total_rows>25&&<div className="actions"><Button variant="soft" disabled={busy||data.page<=1} onClick={()=>load(data.page-1)}>Previous rows</Button>
 <Button variant="soft" disabled={busy||data.page*25>=data.total_rows} onClick={()=>load(data.page+1)}>Next rows</Button></div>}</>}</details>
}
