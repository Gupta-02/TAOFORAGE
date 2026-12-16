'use client'
import {useEffect,useState} from 'react'
import {Button} from './ui'

type Request=(path:string,body?:object)=>Promise<any>

export function TaostatsStatus({request}:{request:Request}){
 const [configured,setConfigured]=useState<boolean>()
 const [error,fail]=useState('')
 useEffect(()=>{request('integrations/taostats/status').then(s=>setConfigured(s.configured)).catch(e=>fail(e.message))},[])
 return <article><h3>Taostats API</h3>
 <p role="status">{error|| (configured===undefined?'Checking configuration…':configured?'Server key configured. Verify by opening subnet data.':'Server key not configured.')}</p>
 <p>Read-only subnet identity and pool data. Keys stay on the API server.</p>
 <a href="https://taostats.io/pro/api-keys" target="_blank" rel="noreferrer">Manage API keys ↗</a>
 {!configured&&<p>Set <code>TAOSTATS_API_KEY</code> in the backend environment, then restart the API.</p>}
 </article>
}

type StatsRow=Record<string,string|number|boolean|null>
type StatsSnapshot={source:string,observed_at:string,rows:StatsRow[]}
const display=(value:unknown)=>value==null?'Unavailable':String(value)
const timestamp=(value:unknown)=>typeof value==='string'&&!Number.isNaN(Date.parse(value))
 ?new Date(value).toLocaleString():'Unavailable'

export function TaostatsSubnet({request,netuid}:{request:Request,netuid:number}){
 const [data,setData]=useState<any>(),[metrics,setMetrics]=useState<StatsSnapshot>(),[neurons,setNeurons]=useState<StatsSnapshot>()
 const [history,setHistory]=useState<StatsSnapshot & {page:number}>()
 const [error,fail]=useState(''),[busy,wait]=useState(false)
 async function load(view:'overview'|'metrics'|'neurons'|'history',page=1){
  wait(true);fail('')
  try{
   const result=await request('subnets/'+netuid+'/taostats?view='+view+'&page='+page)
   if(view==='metrics')setMetrics(result)
   else if(view==='neurons')setNeurons(result)
   else if(view==='history')setHistory(result)
   else setData(result)
  }
  catch(error){fail((error as Error).message)}
  finally{wait(false)}
 }
 const metric=metrics?.rows[0]
 return <section>
  <div className="actions">
   <Button variant="soft" disabled={busy} onClick={()=>load('overview')}>TaoStats overview</Button>
   <Button variant="soft" disabled={busy} onClick={()=>load('metrics')}>Emission</Button>
   <Button variant="soft" disabled={busy} onClick={()=>load('neurons')}>Metagraph sample</Button>
   <Button variant="soft" disabled={busy} onClick={()=>load('history')}>Emission history</Button>
  </div>
  {busy&&<p role="status">Loading TaoStats…</p>}
  {error&&<p role="alert">{error}</p>}
  {data&&<><p>{data.source} · Fetched {timestamp(data.observed_at)}</p>
   <dl><dt>Identity</dt><dd>{display(data.identity?.subnet_name)}</dd>
   <dt>Pool price</dt><dd>{display(data.pool?.price)}</dd>
   <dt>TAO in pool (RAO)</dt><dd>{display(data.pool?.tao_in_pool)}</dd>
   <dt>Pool data timestamp</dt><dd>{timestamp(data.pool?.timestamp)}</dd></dl></>}
  {metrics&&<><p>{metrics.source} · Fetched {timestamp(metrics.observed_at)}</p>
   {metric?<dl><dt>TAO pool emission (RAO)</dt><dd>{display(metric.emission)}</dd>
   <dt>Miner share</dt><dd>{display(metric.miner_share)}</dd>
   <dt>Data timestamp</dt><dd>{timestamp(metric.timestamp)}</dd></dl>:<p>No emission row returned.</p>}</>}
  {history&&<><p>{history.source} · Finney daily history · Page {history.page} · Fetched {timestamp(history.observed_at)}</p>
   {history.rows.length?<ul>{history.rows.map((row,index)=><li key={index}>
    Block {display(row.block_number)} · {display(row.emission)} RAO · {timestamp(row.timestamp)}
   </li>)}</ul>:<p>No historical rows on this page.</p>}
   <Button variant="soft" disabled={busy||history.page===1} onClick={()=>load('history',history.page-1)}>Previous history page</Button>
   <Button variant="soft" disabled={busy||history.rows.length<20||history.page>=50} onClick={()=>load('history',history.page+1)}>Next history page</Button></>}
  {neurons&&<><p>{neurons.source} · Fetched {timestamp(neurons.observed_at)} · Up to 20 neurons</p>
   {neurons.rows.length?<ul>{neurons.rows.map((row,index)=><li key={index}>
     UID {display(row.uid)} · Validator permit {display(row.validator_permit)} · Incentive {display(row.incentive)} · {timestamp(row.timestamp)}
   </li>)}</ul>:<p>No metagraph rows returned.</p>}</>}
 </section>
}

export function TaostatsNetwork({request}:{request:Request}){
 const [data,setData]=useState<StatsSnapshot>(),[error,fail]=useState(''),[busy,wait]=useState(false)
 async function load(){
  wait(true);fail('')
  try{setData(await request('integrations/taostats/network'))}
  catch(error){fail((error as Error).message)}
  finally{wait(false)}
 }
 const row=data?.rows[0]
 return <article><h3>Finney network statistics</h3>
  <Button variant="soft" disabled={busy} onClick={load}>{busy?'Loading…':'Load TaoStats network data'}</Button>
  {error&&<p role="alert">{error}</p>}
  {data&&<p>{data.source} · Fetched {timestamp(data.observed_at)}</p>}
  {row?<dl><dt>Block</dt><dd>{display(row.block_number)}</dd><dt>Subnets</dt><dd>{display(row.subnets)}</dd>
  <dt>Data timestamp</dt><dd>{timestamp(row.timestamp)}</dd></dl>:data&&<p>No network statistics returned.</p>}
 </article>
}

export function TaostatsResearch({request}:{request:Request}){
 const [address,setAddress]=useState(''),[view,setView]=useState('history')
 const [page,setPage]=useState(1),[data,setData]=useState<StatsSnapshot & {pagination?:{next_page:number|null}}>()
 const [error,fail]=useState(''),[busy,wait]=useState(false)
 async function load(next=1){
  wait(true);fail('');setData(undefined)
  try{
   const path=view==='price'?'integrations/taostats/price?page='+next:
    'integrations/taostats/account/'+encodeURIComponent(address.trim())+'?view='+view+'&page='+next
   const result=await request(path);setData(result);setPage(next)
  }catch(e){fail((e as Error).message)}finally{wait(false)}
 }
 return <article><h3>TaoStats research</h3><p>Public Finney provider records. Amounts retain the provider’s original units.</p>
  <form onSubmit={e=>{e.preventDefault();void load()}}>
   <label>Data view<select value={view} onChange={e=>{setView(e.target.value);setData(undefined);setPage(1)}}>
    <option value="history">Account balance history</option><option value="portfolio">Alpha portfolio</option>
    <option value="validator">Validator performance history</option><option value="price">TAO price history</option>
   </select></label>
   {view!=='price'&&<label>Public SS58 address<input value={address} onChange={e=>setAddress(e.target.value)} required/></label>}
   <Button disabled={busy}>Load provider data</Button>
  </form>
  {error&&<p role="alert">{error}</p>}{busy&&<p role="status">Loading provider data…</p>}
  {data&&<><p>{data.source} · Fetched {timestamp(data.observed_at)} · Page {page}</p>
   {data.rows.length?data.rows.map((row,i)=><details key={i}><summary>Record {i+1} · {display(row.timestamp??row.updated_at)}</summary>
    <dl>{Object.entries(row).map(([key,value])=><div key={key}><dt>{key}</dt><dd>{display(value)}</dd></div>)}</dl></details>):<p>No records returned.</p>}
   {view!=='portfolio'&&<div className="actions"><Button variant="soft" disabled={busy||page===1} onClick={()=>load(page-1)}>Previous page</Button>
   <Button variant="soft" disabled={busy||!data.pagination?.next_page||page>=50} onClick={()=>load(page+1)}>Next page</Button></div>}
  </>}
 </article>
}
