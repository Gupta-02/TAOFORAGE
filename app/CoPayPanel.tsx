'use client'

import {useEffect,useMemo,useState} from 'react'
import {Button} from './ui'

type Resource={id:string;title:string;description:string;method:string;tags?:string[];
 buyNowPriceUsd?:string;upstreamPriceUsd?:string;defaultMaxAgeSeconds?:number;ttlSeconds?:number;
 source?:string;example?:{query?:Record<string,string>}}
type Catalog={source:string;observed_at:string;resources:Resource[]}
type Quote={source:string;observed_at:string;payment_status:string;
 quote:{canonical:string;rails:{rail:string;network:string;decision:string;due?:string;explain?:string}[]}}
type Request=(path:string,body?:object)=>Promise<any>

export default function CoPayPanel({request}:{request:Request}){
 const [catalog,setCatalog]=useState<Catalog>()
 const [selected,setSelected]=useState('')
 const [query,setQuery]=useState('')
 const [tag,setTag]=useState('all')
 const [parameters,setParameters]=useState<Record<string,string>>({})
 const [maxAge,setMaxAge]=useState('')
 const [maxPrice,setMaxPrice]=useState('')
 const [quote,setQuote]=useState<Quote>()
 const [stats,setStats]=useState<any>()
 const [accountAddress,setAccountAddress]=useState('')
 const [account,setAccount]=useState<any>()
 const [tools,setTools]=useState<{name:string;description:string}[]>()
 const [researchQuestion,setResearchQuestion]=useState('')
 const [research,setResearch]=useState<any>()
 const [researchHistory,setResearchHistory]=useState<any[]>([])
 const [error,setError]=useState('')
 const [busy,setBusy]=useState(false)

 async function refresh(){
  setBusy(true);setError('')
  try{const result=await request('integrations/copay/catalog') as Catalog
   setCatalog(result)
   if(!selected||!result.resources.some(row=>row.id===selected)){
    const first=result.resources[0]
    setSelected(first?.id||'')
    setParameters(first?.example?.query||{})
    setMaxAge(String(first?.defaultMaxAgeSeconds??''))
   }}
  catch(reason){setError((reason as Error).message)}finally{setBusy(false)}
 }
 useEffect(()=>{void refresh()},[])
 useEffect(()=>{request('integrations/copay/research').then(setResearchHistory).catch(()=>{})},[])
 const current=catalog?.resources.find(row=>row.id===selected)
 const tags=useMemo(()=>Array.from(new Set(catalog?.resources.flatMap(row=>row.tags||[])||[])).sort(),[catalog])
 const filtered=catalog?.resources.filter(row=>(tag==='all'||row.tags?.includes(tag))&&
  `${row.id} ${row.title} ${row.description}`.toLowerCase().includes(query.toLowerCase()))||[]
 function select(resource:Resource){setSelected(resource.id);setParameters(resource.example?.query||{});
  setMaxAge(String(resource.defaultMaxAgeSeconds??''));setQuote(undefined);setError('')}
 async function getQuote(){
  if(!current)return
  setBusy(true);setError('');setQuote(undefined)
  try{const result=await request('integrations/copay/quote/'+encodeURIComponent(current.id),{
   params:parameters,max_age_seconds:maxAge===''?null:Number(maxAge),max_wait_seconds:0,
   max_price_usd:maxPrice===''?null:maxPrice}) as Quote
   setQuote(result)}catch(reason){setError((reason as Error).message)}finally{setBusy(false)}
 }
 async function loadReadOnly(path:string,done:(value:any)=>void){
  setBusy(true);setError('')
  try{done(await request(path))}catch(reason){setError((reason as Error).message)}finally{setBusy(false)}
 }
 async function planResearch(){
  setBusy(true);setError('');setResearch(undefined)
  try{
   const result=await request('integrations/copay/research',{question:researchQuestion})
   setResearch(result)
   if(result.id)setResearchHistory(old=>[result,...old].slice(0,30))
  }catch(reason){setError((reason as Error).message)}finally{setBusy(false)}
 }
 return <article><div className="row"><div><h3>CoPay research marketplace</h3>
  <p>Optional testnet data. Browse and quote without purchasing.</p></div>
  <Button type="button" variant="soft" disabled={busy} onClick={refresh}>Refresh catalog</Button></div>
  {catalog&&<p className="muted">{catalog.resources.length} live resources · {catalog.source} · Updated {new Date(catalog.observed_at).toLocaleString()}</p>}
  {error&&<p role="alert">{error}</p>}{busy&&<p role="status">Loading CoPay…</p>}
  {catalog&&<><div className="row"><label>Search resources<input value={query} onChange={event=>setQuery(event.target.value)} placeholder="Search catalog"/></label>
   <label>Category<select value={tag} onChange={event=>setTag(event.target.value)}><option value="all">All categories</option>
   {tags.map(value=><option key={value} value={value}>{value}</option>)}</select></label></div>
   {!filtered.length&&<p>No matching CoPay resources.</p>}
   <div className="copay-catalog" role="list" aria-label="CoPay resources">{filtered.slice(0,30).map(row=><div role="listitem" key={row.id}><button type="button"
    aria-pressed={selected===row.id} onClick={()=>select(row)}><strong>{row.title}</strong><span>{row.id} · {row.method} · Buy now ${row.buyNowPriceUsd??'Unavailable'}</span></button></div>)}</div>
   {filtered.length>30&&<p>Showing 30 of {filtered.length} resources. Narrow the search to see more.</p>}
  </>}
  {current&&<div className="copay-detail"><h4>{current.title}</h4><p>{current.description}</p>
   <p>{current.method} · {current.tags?.join(', ')||'Uncategorized'} · Source {current.source||'Unknown'}</p>
   <p>Upstream ${current.upstreamPriceUsd??'Unavailable'} · Buy now ${current.buyNowPriceUsd??'Unavailable'} · Reuse window up to {current.ttlSeconds??'Unknown'} seconds.</p>
   {current.method==='GET'?<><div className="copay-params">{Object.entries(current.example?.query||{}).map(([key,value])=><label key={key}>{key}
    <input value={parameters[key]??value} maxLength={256} onChange={event=>setParameters(old=>({...old,[key]:event.target.value}))}/></label>)}</div>
    <div className="row"><label>Maximum age (seconds)<input type="number" min="0" max={Math.min(86400,current.ttlSeconds??86400)} value={maxAge} onChange={event=>setMaxAge(event.target.value)}/></label>
    <label>Optional price cap (USD)<input type="number" min="0" max="100" step="0.000001" value={maxPrice} onChange={event=>setMaxPrice(event.target.value)}/></label></div>
    <Button type="button" disabled={busy} onClick={getQuote}>Get free quote</Button></>:<p>Read-only quoting for POST resources is not available yet.</p>}
   {quote&&<div role="status"><h4>Quote · no purchase made</h4><p>{quote.quote.canonical}</p>
    {quote.quote.rails.map(rail=><p key={rail.rail}><strong>{rail.rail}</strong> · {rail.network} · {rail.decision} · Due {rail.due??'Unavailable'} rail units. {rail.explain}</p>)}
    <small>{quote.source} · {new Date(quote.observed_at).toLocaleString()}</small></div>}
   <p className="muted">Payment is disabled in TaoForge. A quote is informational and does not reserve a purchase.</p>
  </div>}
  <details><summary>CoPay public account, books and MCP tools</summary>
   <div className="actions"><Button type="button" variant="soft" disabled={busy} onClick={()=>loadReadOnly('integrations/copay/stats',setStats)}>Load public books</Button>
   <Button type="button" variant="soft" disabled={busy} onClick={()=>loadReadOnly('integrations/copay/mcp/tools',(value:any)=>setTools(value.tools))}>Discover MCP tools</Button></div>
   {stats&&<div><p>{stats.stats.purchases} recorded purchases · {stats.stats.consumers} consumers · Savings ${stats.stats.savingsUsd}.</p>
    <p>{stats.source} · {new Date(stats.observed_at).toLocaleString()}</p>
    {stats.stats.rails.map((rail:any)=><p key={rail.id}>{rail.id} · {rail.network} · {rail.token} · Savings ${rail.savingsUsd}</p>)}</div>}
   {tools&&<ul>{tools.map(tool=><li key={tool.name}><strong>{tool.name}</strong> · {tool.description}</li>)}</ul>}
   <form onSubmit={event=>{event.preventDefault();void loadReadOnly('integrations/copay/account/'+accountAddress,setAccount)}}>
    <label>Public EVM address<input value={accountAddress} required pattern="0x[0-9a-fA-F]{40}" placeholder="0x…" onChange={event=>setAccountAddress(event.target.value)}/></label>
    <Button disabled={busy}>Look up credits</Button></form>
   {account&&<div><p>Credits for {account.account.agent}</p>
    {Object.entries(account.account.creditsUsd).map(([rail,amount])=><p key={rail}>{rail} · ${String(amount)}</p>)}
    <p>{account.account.history.length} recent ledger entries · {account.source} · {new Date(account.observed_at).toLocaleString()}</p></div>}
  </details>
  <section className="copay-research"><h4>Research planning · no paid fetch</h4>
   <p>Find matching public catalog resources and save their free quotes in this workspace. No paid content is retrieved.</p>
   <form onSubmit={event=>{event.preventDefault();void planResearch()}}>
    <label>Research question<input value={researchQuestion} minLength={3} maxLength={240} required
     placeholder="e.g. BTC market price" onChange={event=>setResearchQuestion(event.target.value)}/></label>
    <Button disabled={busy}>Find and save quote options</Button>
   </form>
   {research&&<div role="status"><p>{research.message||research.interpretation}</p>
    {research.recommendations?.map((item:any)=><p key={item.resource_id}><strong>{item.title}</strong> · {item.status}
     {item.status==='quoted_only'&&<> · {item.quote.rails?.length||0} payment rails · {item.source}</>}
     {item.error&&<> · {item.error}</>}</p>)}
   </div>}
   <details><summary>Research history</summary>
    {researchHistory.length?researchHistory.map(item=><p key={item.id}>#{item.id} · {item.question} · {item.recommendations.length} resource options · {item.created||item.observed_at}</p>):<p>No saved research yet.</p>}
   </details>
  </section>
 </article>
}
