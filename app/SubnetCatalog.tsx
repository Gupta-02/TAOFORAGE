import {useEffect,useState} from 'react'
import {Button} from './ui'
import {TaostatsSubnet} from './TaostatsIntegration'
import ValidatorBinding from './ValidatorBinding'
import HotkeyPlan from './HotkeyPlan'
import ChainMetagraph from './ChainMetagraph'

type Subnet={netuid:number,name:string}
type Listing={network:string,observed_at:string,block_number?:number,source?:string,subnets:Subnet[]}
type Saved=Subnet & {network:string,registered_at:string,observed_at:string,block_hash?:string,tempo?:number,chain_registered_at?:number}
type Request=(path:string,body?:object)=>Promise<any>

export default function SubnetCatalog({request,onRegistered,openLab,publicView=false}:{request:Request,onRegistered?:()=>Promise<void>,openLab?:()=>void,publicView?:boolean}){
 const [listing,setListing]=useState<Listing>()
 const [network,setNetwork]=useState<'finney'|'test'|'local'>('test')
 const networkLabel=network==='local'?'Local Subtensor':network==='test'?'Bittensor testnet':'Bittensor mainnet'
 const [saved,setSaved]=useState<Saved[]>()
 const [expanded,setExpanded]=useState('')
 const [query,search]=useState('')
 const [limit,setLimit]=useState(12)
 const [pending,setPending]=useState(false)
 const [message,notify]=useState('')
 const [error,fail]=useState('')
 const refresh=async()=>setSaved(await request('subnets'))
 useEffect(()=>{if(!publicView)refresh().catch(err=>fail(err.message))},[publicView])
 async function perform(work:()=>Promise<void>){
  setPending(true);notify('');fail('')
  try{await work()}catch(err){fail((err as Error).message)}
  finally{setPending(false)}
 }
 const matching=listing?.subnets.filter(row=>`${row.netuid} ${row.name}`.toLowerCase().includes(query.trim().toLowerCase()))||[]
 return <article>
  <div className="row"><h3>{networkLabel}</h3><Button variant="soft" disabled={pending} onClick={()=>perform(async()=>{setListing(await request('subnets/discovery?network='+network));if(!publicView)await refresh()})}>{listing?'Refresh discovery':network==='local'?'Discover local subnets':network==='test'?'Discover testnet subnets':'Discover Finney subnets'}</Button></div>
  <label>Showcase network<select value={network} disabled={pending} onChange={e=>{setNetwork(e.target.value as 'finney'|'test'|'local');setListing(undefined);search('');setLimit(12);fail('');notify('')}}><option value="finney">Mainnet · Finney</option><option value="test">Testnet · Test</option>{publicView&&<option value="local">Local development</option>}</select></label>
  <p role="status">{network==='local'?'Local development · Loopback RPC.':network==='test'?'Testnet showcase · Read-only public test chain.':'Mainnet · Read-only public chain.'} </p>
  <p>{publicView?'Read-only chain discovery.':'Workspace registration saves a local record.'}</p>
  {error&&<p role="alert">{error}</p>}
  <div role="status">{pending?'Working…':message}</div>
  {!publicView&&<><h4>Registered subnets</h4>
  {saved?.length?<ul>{saved.map(row=><li key={row.network+row.netuid}><details onToggle={e=>{if(e.currentTarget.open)setExpanded(row.network+row.netuid);else setExpanded('')}}><summary><strong>{row.network==='test'?'Testnet':'Mainnet'} · SN {row.netuid} · {row.name}</strong><span>Details ＋</span></summary><p>{row.network==='test'?'Testnet':'Finney'} · Validator setup required</p><dl><dt>Chain registration block</dt><dd>{row.chain_registered_at??"Unknown"}</dd><dt>Tempo</dt><dd>{row.tempo??"Unknown"} blocks</dd><dt>Snapshot observed</dt><dd>{new Date(row.observed_at).toLocaleString()}</dd>{row.block_hash&&<><dt>Finalized block hash</dt><dd><code>{row.block_hash}</code></dd></>}<dt>Saved to workspace</dt><dd>{new Date(row.registered_at).toLocaleString()}</dd></dl>{expanded===row.network+row.netuid&&<ValidatorBinding request={request} network={row.network} netuid={row.netuid} open={openLab!} changed={onRegistered!}/>} {expanded===row.network+row.netuid&&row.network==='test'&&<HotkeyPlan request={request} netuid={row.netuid}/>} {row.network==='finney'&&<TaostatsSubnet request={request} netuid={row.netuid}/>}</details></li>)}</ul>:saved&&<p>No subnets registered.</p>}</>}
  {listing&&<>
   <p>{listing.subnets.length} subnets observed on {networkLabel} · {listing.source??'Subtensor'}{listing.block_number!==undefined&&' · Finalized block '+listing.block_number} · {new Date(listing.observed_at).toLocaleString()}</p>
   <input aria-label="Search network subnets" value={query} placeholder="Search by netuid or name" onChange={e=>{search(e.target.value);setLimit(12)}}/>
   {!matching.length&&<p>No matching subnets.</p>}
   <ul>{matching.slice(0,limit).map(row=>{
    const registered=saved?.some(item=>item.netuid===row.netuid&&item.network===network)
    return <li className={publicView?"record":"row record"} key={row.netuid}><span>SN {row.netuid} · {row.name}</span>
     <ChainMetagraph key={network+':'+row.netuid} request={request} network={network} netuid={row.netuid} publicView={publicView}/>
     {publicView?(network==='finney'&&<details><summary>TaoStats details</summary><TaostatsSubnet request={request} netuid={row.netuid}/></details>):<Button variant="soft" disabled={pending||!saved||registered} onClick={()=>perform(async()=>{const item=await request('subnets',{netuid:row.netuid,network});setSaved(previous=>[...(previous||[]),item]);notify(`Registered SN ${row.netuid}`);await onRegistered?.()})}>{registered?'Registered':`Register SN ${row.netuid}`}</Button>}
    </li>
   })}</ul>
   {matching.length>limit&&<Button variant="soft" onClick={()=>setLimit(limit+12)}>Show more</Button>}
  </>}
 </article>
}
