'use client'
import {useState} from 'react'
import {Button} from './ui'

type Request=(path:string,body?:object)=>Promise<any>
export default function HotkeyPlan({request,netuid}:{request:Request,netuid:number}){
 const [plan,setPlan]=useState<any>(),[error,fail]=useState(''),[busy,wait]=useState(false)
 const [receipt,setReceipt]=useState<any>()
 async function prepare(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();wait(true);fail('');setPlan(undefined)
  const data=Object.fromEntries(new FormData(e.currentTarget))
  try{setPlan(await request('testnet/hotkey-plans',{...data,netuid}))}
  catch(e){fail((e as Error).message)}finally{wait(false)}
 }
 return <section><h4>Testnet hotkey registration</h4>
 <p>Prepare a capped registration for this subnet. Signing and submission happen separately in the official Bittensor CLI.</p>
 <form onSubmit={prepare}><label>Public SS58 hotkey<input name="hotkey" required minLength={46} maxLength={50}/></label>
 <label>Maximum registration cost (test TAO)<input name="max_burn_tao" type="number" min="0.000000001" max="1000000" step="0.000000001" required/></label>
 <Button disabled={busy}>Prepare registration plan</Button></form>
 {error&&<p role="alert">{error}</p>}
 {plan&&<><p>{plan.status}</p><p>Review the fee and effects first.</p>
 <pre className="scroll">{plan.preview_command}</pre><details><summary>Submission command</summary>
 <p>Run only after reviewing the dry run and selecting the intended coldkey in your CLI.</p>
 <pre className="scroll">{plan.submit_command}</pre></details></>}
 <form onSubmit={async e=>{
  e.preventDefault();wait(true);fail('');setReceipt(undefined)
  const form=new FormData(e.currentTarget)
  try{setReceipt(await request('testnet/receipts/verify',{transaction_hash:form.get('hash'),block_number:Number(form.get('block'))}))}
  catch(e){fail((e as Error).message)}finally{wait(false)}
 }}><h4>Check finalized inclusion</h4>
 <label>Extrinsic hash<input name="hash" required pattern="0x[0-9a-fA-F]{64}"/></label>
 <label>Block number<input name="block" type="number" min="0" max="4294967295" required/></label>
 <Button disabled={busy}>Check testnet inclusion</Button></form>
 {receipt&&<p>{receipt.status} · block {receipt.block_number} · Dispatch and registration match remain unverified.</p>}
 </section>
}
