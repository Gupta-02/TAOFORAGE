'use client'
import {useEffect,useState} from 'react'
import {usePathname,useRouter} from 'next/navigation'
import {sections,workspacePath} from './workspace-sections'
import {Brand,Button,Theme} from './ui'
import {pages,icons} from './Preview'
import SubnetCatalog from './SubnetCatalog'
import {TaostatsStatus,TaostatsResearch} from './TaostatsIntegration'
import WorkspaceSwitcher from './WorkspaceSwitcher'
import WalletConnect,{watchWalletAccount,clearWalletConnection} from './WalletConnect'
import FindingRegistry from './FindingRegistry'
import ReportPanel from './ReportPanel'
import ExternalPanel from './ExternalPanel'
import CoPayPanel from './CoPayPanel'
import {BorderBeam} from './magicui/BorderBeam'
import {MagicCard} from './magicui/MagicCard'
import TicketVault from './TicketVault'
import WalletIntelligence from './WalletIntelligence'
import {Comparison,Metric,Finding,download} from './Evidence'
type Entry={id:number,kind:string,data:any,created:string}
const versions=['Local simulation v1','Quality cap v2','Trusted scorer v1','Trusted scorer v2']
const isTrusted=(version:string)=>version.startsWith('Trusted scorer ')
const scenarios=['Cached response','Quality mismatch','Boundary tie']
async function api(path:string,body?:object){
 const res=await fetch('/api/v1/'+path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json',Authorization:sessionStorage.taotoken||'','X-Workspace-ID':sessionStorage.taoWorkspace||'',...(body&&path.startsWith('reports/')?{'Idempotency-Key':crypto.randomUUID()}:{})},body:JSON.stringify(body)})
 if(res.status===401)sessionStorage.removeItem('taotoken')
 const out=await res.json().catch(()=>({detail:'Local API unavailable'}))
 if(!res.ok)throw Error(typeof out.detail==='string'?out.detail:'Check the input values.')
 return out
}
export default function Workspace({start}:{start:string}){
 const [state,setState]=useState<{name:string,account:string,role:string,live_subnet_count:number,items:Entry[]}>(),[busy,wait]=useState(false),[error,fail]=useState(''),[demoMode,setDemoMode]=useState(false)
 const pathname=usePathname()
 const router=useRouter()
 const routeSection=sections.findIndex(([slug])=>pathname==='/workspace/'+slug)
 const [fallbackPage,setFallbackPage]=useState(start==='demo'?2:0)
 const page=routeSection<0?fallbackPage:routeSection
 function go(index:number){
  if(routeSection<0&&start!=='demo')setFallbackPage(index)
  else router.push(workspacePath(index))
 }
 const [index,pick]=useState(0),[scenario,choose]=useState(scenarios[0]),[quality,setQ]=useState('68'),[base,setBase]=useState<Metric[]>(),[search,filter]=useState(''),[selected,select]=useState(0)
 const [dataset,setDataset]=useState('synthetic-eight/v1'),[datasets,setDatasets]=useState<{id:string,name:string}[]>([])
 const [jobs,setJobs]=useState<Record<number,{status:string,run_id:number|null,error:string|null}>>({})
 const loadJobs=async()=>setJobs(Object.fromEntries((await api('assessment-jobs')).map(
  (job:{draft_id:number})=>[job.draft_id,job])))
 useEffect(()=>{
  if(!state||page!==3)return
  const poll=()=>loadJobs().catch(()=>{})
  void poll()
  const interval=window.setInterval(poll,2000)
  return ()=>window.clearInterval(interval)
 },[state?.name,page])
 const [strategies,setStrategies]=useState<{id:string}[]>(scenarios.map(id=>({id})))
 useEffect(()=>{
  if(!state||page!==2)return
  Promise.all([api('datasets'),api('strategies')]).then(([d,s])=>{setDatasets(d);setStrategies(s)}).catch(()=>{})
 },[state?.name,page])
 async function action(fn:()=>Promise<void>){
  wait(true);fail('')
  try{await fn()}catch(e){fail((e as Error).message)}finally{wait(false)}
 }
 const refresh=async()=>setState(await api('state'))
 const enter=async()=>{
  try{
   if(!sessionStorage.taotoken){
    sessionStorage.removeItem('taoWorkspace')
    sessionStorage.taotoken=(await api('guest',{})).token
   }
   await refresh()
  }catch{
   // Vercel can serve the public demo before an API origin is configured.
   // Keep the interactive shell usable and clearly local until the API is connected.
   sessionStorage.taotoken='demo.local'
   setDemoMode(true)
   setState({name:'Vercel demo workspace',account:'guest.demo',role:'guest',live_subnet_count:0,items:[]})
   setDatasets([{id:'synthetic-eight/v1',name:'Eight varied miners'}])
  }
 }
 function useWallet(token:string){
  sessionStorage.removeItem('taoWorkspace')
  sessionStorage.taotoken=token
  router.replace(workspacePath(0))
 }
 useEffect(()=>{if(start==='demo')action(enter)},[])
 useEffect(()=>{
  if(!state?.account||!/^(wallet|bittensor)\./.test(state.account))return
  let ending=false
  return watchWalletAccount(state.account,()=>{
   if(ending)return
   ending=true
   void api('logout',{}).catch(()=>{}).finally(()=>{
    clearWalletConnection();sessionStorage.removeItem('taotoken');sessionStorage.removeItem('taoWorkspace')
    location.href='/?workspace=wallet'
   })
  })
 },[state?.account])
 const notice=<div role="status">{demoMode&&<p className="lab-note">Demo mode: the production API is not configured for this deployment. Results are local simulations and are not persisted.</p>}{error&&<p className="error">{error}</p>}{busy&&'Working…'}</div>
 if(!state)return <div className="auth"><Brand/>{start==='demo'?
  <>{notice}{error&&<><Button onClick={()=>action(enter)}>Retry</Button><Button variant="soft" onClick={()=>{sessionStorage.removeItem('taoWorkspace');location.reload()}}>Open personal workspace</Button></>}</>:
  <div className="wallet-connect-card"><div className="wallet-connect-inner">
   <div className="wallet-connect-header"><span className="wallet-connect-mark" aria-hidden="true">τ</span>
    <h2>Connect wallet</h2><p>Choose a compatible wallet to access your TaoForge workspace.</p></div>
   <WalletConnect onConnected={useWallet}/>
   <div className="wallet-connect-footer"><a className="wallet-guest-link" href={workspacePath(2)}>Continue as guest</a>
    <span>We only request a signature. Never share your seed phrase.</span></div>
  </div><BorderBeam duration={8} size={100}/></div>}</div>
 const items=state.items,runs=items.filter(x=>x.kind==='run'),adapters=[{subnet:'SN 01',version:versions[0]},...items.filter(x=>x.kind==='adapter').reverse().map(x=>x.data)]
 const current=adapters[index]||adapters[0],trusted=isTrusted(current.version)
 const available=strategies.filter(s=>trusted?!['Quality mismatch','Boundary tie'].includes(s.id):scenarios.includes(s.id))
 const config={...current,scenario:available.some(s=>s.id===scenario)?scenario:scenarios[0],quality:+quality,dataset}
 const demoBaseline=(quality:number):Metric[]=>Array.from({length:8},(_,i)=>({score:Math.max(1,Math.min(100,quality-(i%3)*3)),weight:0,rank:i+1})).map((m,_,all)=>({...m,weight:Math.round(m.score/all.reduce((s,x)=>s+x.score,0)*1000)/10}))
 const demoRun=(baseline:Metric[])=>{
  const observed=baseline.map((m,i)=>({...m,score:i===0?Math.min(100,m.score+12):m.score,weight:0}))
  const total=observed.reduce((s,m)=>s+m.score,0)
  const ranked=[...observed].map((m,i)=>({...m,weight:Math.round(m.score/total*1000)/10,rank:i+1})).sort((a,b)=>b.score-a.score||a.rank-b.rank)
  const final=observed.map(m=>({...m,rank:ranked.findIndex(x=>x===m)+1,weight:Math.round(m.score/total*1000)/10}))
  return {baseline,observed:final,finding:final[0].score>baseline[0].score?'Cached response influence':'No material deviation',severity:final[0].score>baseline[0].score?'Medium':'None',description:'Local deterministic demo observation.',component:'Scoring output',expected:String(baseline[0].score),actual:String(final[0].score),delta:final[0].score-baseline[0].score,impact:'Demonstration only; no economic or on-chain impact is inferred.',recommendation:'Connect a production API to persist and verify this assessment.',logs:['demo: deterministic baseline generated','demo: controlled observation applied']}
 }
 const run=runs.find(x=>x.id===selected)||runs[0],result=run?.data.result
 const latest=(kind:string)=>items.find(x=>x.kind===kind&&x.data.run===run?.id)?.data
 const fix=latest('fix'),replay=latest('replay')
 function switchPage(i:number){go(i);fail('');window.scrollTo({top:0,behavior:'instant'})}
 const history=(list:Entry[])=>list.length?list.map(x=><button className="record" key={x.id} onClick={()=>{select(x.id);switchPage(6)}}>#{x.id} · {x.data.config.subnet} · {x.data.config.scenario} · {x.data.result.severity} · Completed ↗</button>):<p>No assessments yet.</p>
 const lab=<Button onClick={()=>switchPage(2)}>Open ForgeLab</Button>
 const account=<>{state.account?.startsWith('guest.')&&<a href="/?workspace=wallet">Connect wallet</a>}<button onClick={()=>action(async()=>{try{await api('logout',{})}finally{clearWalletConnection();sessionStorage.removeItem('taotoken');sessionStorage.removeItem('taoWorkspace');location.href='/'}})}>{/^(wallet|bittensor)\./.test(state.account)?'Disconnect wallet':'Exit workspace'}</button></>
 return <div className="workspace"><aside aria-label="Workspace sections"><Brand/>{pages.map((n,i)=>{const Icon=icons[i];return <button key={n} className={page===i?'chosen':''} onClick={()=>switchPage(i)}><Icon size={17}/>{n}</button>})}</aside>
 <main><div className="row"><a href="/">TaoForge</a><WorkspaceSwitcher request={api}/><Theme/><details className="profile"><summary>{state.account?.startsWith('guest.')?'Guest':/^(wallet|bittensor)\./.test(state.account)?state.account.split('.')[1].slice(0,6)+'…'+state.account.slice(-4):state.account} ▾</summary><div className="dropdown">{account}</div></details></div>
 <select aria-label="Navigation" className="phone" value={page} onChange={e=>switchPage(+e.target.value)}>{pages.map((n,i)=><option key={n} value={i}>{n}</option>)}</select>
 {page===2&&<span className="lab-kicker">EXPERIMENT WORKSPACE <span> / 01</span></span>}
 <h2>{pages[page]}</h2><p>{page===1?"Subnet discovery and validator adapters":page===2?"Configure a controlled test, compare scores, and save reproducible evidence.":"Controlled datasets and local scoring"}</p>{notice}
 {page===0&&<><MagicCard className="workspace-magic-panel"><article><h3>{new Set(adapters.map(a=>a.subnet)).size} subnets · {runs.length} completed assessments</h3><p>{state.live_subnet_count} registered Finney subnets · Local simulation adapter ready</p>{['High','Medium','None'].map(s=><p key={s}>{s} risk · {runs.filter(x=>x.data.result.severity===s).length}</p>)}{lab}</article></MagicCard><MagicCard className="workspace-magic-panel"><article><h3>Recent activity</h3>{history(runs.slice(0,5))}<button onClick={()=>go(8)}>Latest reports →</button></article></MagicCard></>}
 {page===1&&<><SubnetCatalog request={api} onRegistered={refresh} openLab={()=>go(2)}/><form onSubmit={e=>{e.preventDefault();const body=Object.fromEntries(new FormData(e.currentTarget));action(async()=>{await api('adapter',body);await refresh();pick(adapters.length);setBase(undefined);go(2)})}}>
 <h3>Validator adapters</h3><label>Subnet name<input name="subnet" required maxLength={64} placeholder="My local subnet"/></label><label>Scoring adapter<select name="version">{versions.map(v=><option key={v}>{v}</option>)}</select></label><Button disabled={busy}>Register adapter</Button></form>
 <input aria-label="Search" placeholder="Search registered subnets" value={search} onChange={e=>filter(e.target.value)}/>{adapters.filter(a=>a.subnet.toLowerCase().includes(search.toLowerCase())).map((a,i)=><article key={i}><h3>{a.subnet}</h3><p>{a.version} · Local · {isTrusted(a.version)?'Controlled validator':a.version===versions[0]?'Observed score':'Minimum of quality and observation'}</p>{isTrusted(a.version)&&<button disabled={busy} onClick={()=>action(async()=>{await api('adapters/repin',a);await refresh()})}>Pin current release</button>}{history(runs.filter(x=>x.data.config.subnet===a.subnet&&x.data.config.version===a.version))}</article>)}</>}
 {page===2&&<><MagicCard className="lab-magic-card"><form className="lab-form" onChange={()=>setBase(undefined)} onSubmit={e=>{e.preventDefault();action(async()=>{if(demoMode){if(!base){setBase(demoBaseline(config.quality));return}const id=1;const result=demoRun(base);setState(s=>s&&({...s,items:[...s.items.filter(x=>x.id!==id),{id,kind:'run',data:{config,result},created:new Date().toISOString()}]}));select(id);switchPage(6);return}if(!base){setBase(await api('baseline',config));return}const saved=await api('run',config);await refresh();select(saved.id);switchPage(6)})}}>
 <div className="lab-form-head"><div><span className="lab-step">01 / CONFIGURE</span><h3>Build an assessment</h3><p>Choose the scoring implementation and inputs to test.</p></div><span className="lab-live-dot">LOCAL</span></div>
 <label>Subnet and scoring implementation<select value={index} onChange={e=>pick(+e.target.value)}>{adapters.map((a,i)=><option key={i} value={i}>{a.subnet} · {a.version}</option>)}</select></label><button type="button" onClick={()=>go(1)}>Register another adapter →</button>
 <label>Dataset<select value={dataset} onChange={e=>setDataset(e.target.value)}>{datasets.map(d=><option key={d.id} value={d.id}>{d.name} · {d.id}</option>)}</select></label>
 <label>Scenario<select value={config.scenario} onChange={e=>choose(e.target.value)}>{available.map(s=><option key={s.id}>{s.id}</option>)}</select></label>
 <label>Miner 01 quality (1–100)<input required type="number" min={1} max={100} value={quality} onChange={e=>setQ(e.target.value)}/></label>
 {base&&<p className="lab-baseline">Baseline scores · {base.map(m=>m.score).join(' / ')}</p>}
 <div className="lab-form-actions"><Button disabled={busy}>{base?'Run assessment':'Run baseline'}</Button>
 <button type="button" disabled={busy} onClick={()=>action(async()=>{if(demoMode){setState(s=>s&&({...s,items:[...s.items,{id:1,kind:'draft',data:{config},created:new Date().toISOString()}]}));switchPage(3);return}await api('assessments',config);await refresh();go(3)})}>Save draft</button></div></form></MagicCard>
 <div className="lab-note"><span className="lab-note-mark">i</span><p>{trusted?'Runs the bundled trusted validator against paired controlled inputs.':'Simulation fixtures substitute predetermined observations.'} No on-chain transaction is submitted.</p></div></>}
 {page===3&&<><MagicCard className="workspace-magic-panel"><article><h3>Assessment drafts</h3>
 {items.filter(x=>x.kind==='draft').length===0&&<p>No drafts saved.</p>}
 {items.filter(x=>x.kind==='draft').map(x=><p key={x.id}>#{x.id} · {x.data.config.subnet} · {x.data.config.scenario}
 <span> · {jobs[x.id]?.status||'Draft'} {jobs[x.id]?.error}</span>
 {!jobs[x.id]&&<button disabled={busy} onClick={()=>action(async()=>{await api('assessments/'+x.id+'/queue',{});await loadJobs()})}>Queue draft</button>}
 {['Queued','Running'].includes(jobs[x.id]?.status)&&<button disabled={busy} onClick={()=>action(async()=>{await api('assessments/'+x.id+'/cancel',{});await loadJobs()})}>{jobs[x.id]?.status==='Queued'?'Cancel queued assessment':'Cancel running assessment'}</button>}
 {jobs[x.id]?.run_id&&<button disabled={busy} onClick={()=>action(async()=>{await refresh();select(jobs[x.id].run_id!);switchPage(6)})}>View results</button>}</p>)}</article></MagicCard>
 <MagicCard className="workspace-magic-panel"><article><h3>Completed assessments</h3>{history(runs)}{lab}</article></MagicCard></>}
 {page===4&&<FindingRegistry request={api} runs={runs} open={id=>{select(id);switchPage(6)}}/>}
 {page>=5&&page<=8&&(!run?<article><p>Run an assessment to create evidence.</p>{lab}</article>:<>
 <select aria-label="Assessment" value={run.id} onChange={e=>select(+e.target.value)}>{runs.map(x=><option key={x.id} value={x.id}>#{x.id} · {x.data.config.subnet} · {x.data.config.scenario} · {x.data.result.finding}</option>)}</select>
 <Finding run={run} fix={fix}/>
 {page===5&&<article><Button disabled={busy} onClick={()=>action(async()=>{await api('replay/'+run.id,{});await refresh()})}>Replay inputs</Button>{replay&&<p>{replay.match?'All outputs match':'Output mismatch'} · {result.actual} → {replay.result.actual}</p>}<button onClick={()=>download(run,fix,replay)}>Export evidence ↓</button></article>}
 {page===7&&result.delta>0&&<><form key={run.id} onSubmit={e=>{e.preventDefault();const data=Object.fromEntries(new FormData(e.currentTarget));action(async()=>{await api('mitigations',{...data,run:run.id});await refresh()})}}>
 <label>Mitigation note<input required maxLength={400} name="note" defaultValue="Cap scores at measured quality"/></label>
 <label>Candidate version<select name="version" defaultValue={isTrusted(run.data.config.version)?'Trusted scorer v2':'Quality cap v2'}>{versions.filter(v=>isTrusted(v)===isTrusted(run.data.config.version)).map(v=><option key={v}>{v}</option>)}</select></label>
 <Button disabled={busy}>Register mitigation</Button></form>
 <article><h3>Mitigation attempts</h3>{items.filter(x=>x.kind==='mitigation'&&x.data.run===run.id).map(x=><p key={x.id}>#{x.id} · {x.data.version} · {x.data.note} <button disabled={busy} onClick={()=>action(async()=>{await api('mitigations/'+x.id+'/verify',{});await refresh()})}>Verify candidate</button></p>)}
 {fix&&<strong>Excess score {result.delta} → {fix.result.delta} · {fix.status|| (fix.verified?'Passed':'Failed')}</strong>}</article></>}
 {page===8&&<><ReportPanel key={run.id} reports={items.filter(x=>x.kind==='report'&&x.data.run===run.id)} generate={()=>action(async()=>{await api('reports/'+run.id,{});await refresh()})} busy={busy}/><Button variant='soft' onClick={()=>download(run,fix,replay,true)}>Download technical report</Button></>}
 <Comparison result={result} fixed={fix?.result}/>
 {(page===5||page===7)&&<article><h3>{page===5?'Replay history':'Verification history'}</h3>{items.filter(x=>x.kind===(page===5?'replay':'fix')&&x.data.run===run.id).map(x=><p key={x.id}>{new Date(x.created).toLocaleString()} · {page===5?(x.data.match?'Outputs match':'Output mismatch'):(x.data.verified?'Fixed under tested conditions':'Still reproducible')+' · '+x.data.note}</p>)}</article>}
 {page===11&&<TicketVault/>}
 {page===12&&<WalletIntelligence request={api}/>} 
 <div className="actions">{[5,7,8].filter(i=>i!==page).map(i=><Button key={i} variant="soft" onClick={()=>switchPage(i)}>{pages[i]}</Button>)}</div></>)}
 {page===9&&<><TaostatsStatus request={api}/><TaostatsResearch request={api}/><CoPayPanel request={api}/><ExternalPanel request={api}/><article><h3>Local simulation · Connected</h3><p>JSON evidence export is available in Replay Engine. Read-only Bittensor discovery is available in Subnet Explorer.</p><button onClick={()=>go(5)}>Replay Engine →</button></article></>}
 {page===10&&<article><h3>Appearance</h3>{account}<h3>Activity log</h3>{items.map(x=><p key={x.id}>{new Date(x.created).toLocaleString()} · {x.kind} {x.kind==='audit'&&x.data}</p>)}</article>}</main></div>
}
