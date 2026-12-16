'use client'

import {useState} from 'react'
import {Button} from './ui'

type Balance = {network:string;source:string;block_number:number;observed_at:string;balance:{raw:string;unit:string}|null}

export default function ChainBalance({request}:{request:(path:string)=>Promise<any>}){
 const [data,setData]=useState<Balance>()
 const [error,setError]=useState('')
 const [busy,setBusy]=useState(false)
 const [portfolio,setPortfolio]=useState<any>()
 const [roles,setRoles]=useState<any>()

 async function lookup(event:React.FormEvent<HTMLFormElement>){
  event.preventDefault()
  const form=new FormData(event.currentTarget)
  setData(undefined)
  setPortfolio(undefined)
  setRoles(undefined)
  setError('')
  setBusy(true)
  try{
   setData(await request('chain/'+form.get('network')+'/balances/'+encodeURIComponent(String(form.get('address')).trim())))
  }catch(error){setError((error as Error).message)}
  finally{setBusy(false)}
 }

 return <article><h3>Public TAO balance</h3>
  <form onSubmit={lookup}>
   <label>Balance network<select name="network"><option value="finney">Finney</option><option value="test">Testnet</option><option value="local">Local development</option></select></label>
   <label>Bittensor SS58 address<input name="address" minLength={46} maxLength={50} required/></label>
   <Button variant="soft" disabled={busy}>{busy?'Loading balance…':'Look up balance'}</Button>
   <Button type="button" variant="soft" disabled={busy} onClick={async e=>{
    const form=new FormData(e.currentTarget.form!)
    setError('');setPortfolio(undefined);setBusy(true)
    try{setPortfolio(await request('chain/'+form.get('network')+'/portfolios/'+encodeURIComponent(String(form.get('address')).trim())))}
    catch(error){setError((error as Error).message)}finally{setBusy(false)}
   }}>Load stake portfolio</Button>
   <Button type="button" variant="soft" disabled={busy} onClick={async e=>{
    const form=new FormData(e.currentTarget.form!);setError('');setRoles(undefined);setBusy(true)
    try{setRoles(await request('chain/'+form.get('network')+'/identity/'+encodeURIComponent(String(form.get('address')).trim())))}
    catch(error){setError((error as Error).message)}finally{setBusy(false)}
   }}>Check on-chain roles</Button>
  </form>
  {error&&<p role="alert">{error}</p>}
  {data&&<p>{data.balance?data.balance.raw+' '+data.balance.unit:'Balance unavailable'} · {data.source} · {data.network} finalized block {data.block_number} · {new Date(data.observed_at).toLocaleString()}</p>}
  {portfolio&&<><p>{portfolio.source} · Finalized block {portfolio.block_number}. {portfolio.valuation_note}</p>
   <details><summary>Stake positions and delegations</summary><pre>{JSON.stringify({stakes:portfolio.stakes,delegations:portfolio.delegations},null,2)}</pre></details></>}
  {roles&&<><p>Finalized block {roles.block_number}. {roles.note}</p>
   <pre>{JSON.stringify({hotkey_owner:roles.hotkey_owner,owned_hotkeys:roles.owned_hotkeys,registered_netuid:roles.registered_netuid},null,2)}</pre></>}
 </article>
}
