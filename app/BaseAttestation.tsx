'use client'
import {useEffect,useState} from 'react'
import {Button} from './ui'
import {connectedProvider} from './WalletConnect'

type Provider={request:(input:{method:string,params?:unknown[]})=>Promise<any>}
type Info={chain_id:number,contract:string|null,report_hash:string,calldata:string}
const headers=()=>({Authorization:sessionStorage.taotoken||'','X-Workspace-ID':sessionStorage.taoWorkspace||'','Content-Type':'application/json'})

export default function BaseAttestation({report}:{report:number}){
 const [info,setInfo]=useState<Info>(),[account,setAccount]=useState(''),[tx,setTx]=useState('')
 const [message,setMessage]=useState(''),[busy,wait]=useState(false)
 useEffect(()=>{
  const reset=()=>setAccount('')
  window.addEventListener('taoforge:chain-changed',reset)
  return ()=>window.removeEventListener('taoforge:chain-changed',reset)
 },[])
 useEffect(()=>{
  setInfo(undefined);setAccount('');setTx('');setMessage('')
  fetch('/api/v1/reports/'+report+'/base',{headers:headers()}).then(async r=>{
   if(!r.ok)throw Error('Could not prepare attestation.')
   setInfo(await r.json())
  }).catch(e=>setMessage(e.message))
 },[report])
 function provider():Provider{
  const p=connectedProvider() as Provider|undefined
  if(!p)throw Error('An EVM wallet extension is required.')
  return p
 }
 async function action(fn:()=>Promise<void>){
  wait(true);setMessage('')
  try{await fn()}catch(e){setMessage((e as Error).message||'Wallet request failed.')}finally{wait(false)}
 }
 async function connect(){
  const p=provider()
  const accounts=await p.request({method:'eth_requestAccounts'})
  if(!accounts[0])throw Error('No wallet account selected.')
  if(await p.request({method:'eth_chainId'})!=='0x14a34')
   await p.request({method:'wallet_switchEthereumChain',params:[{chainId:'0x14a34'}]})
  setAccount(accounts[0])
 }
 async function send(){
  if(!info?.contract||!account)return
  const p=provider()
  if(await p.request({method:'eth_chainId'})!=='0x14a34')throw Error('Switch to Base Sepolia first.')
  const active=await p.request({method:'eth_accounts'})
  if(active?.[0]?.toLowerCase()!==account.toLowerCase())throw Error('Wallet account changed. Reconnect before approving.')
  const hash=await p.request({method:'eth_sendTransaction',params:[{from:account,to:info.contract,data:info.calldata,value:'0x0'}]})
  setTx(hash);setMessage('Submitted. Verify after the transaction is mined.')
 }
 async function verify(){
  const r=await fetch('/api/v1/reports/'+report+'/base/verify',{method:'POST',headers:headers(),body:JSON.stringify({transaction_hash:tx})})
  const data=await r.json()
  if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Verification failed.')
  setMessage('Base Sepolia receipt '+data.status+' at block '+data.block+'.')
 }
 return <article><h3>Base Sepolia attestation</h3>
 <p>Publish only the report hash. The transaction requires wallet approval and test ETH for gas.</p>
 {info&&<><p><code>{info.report_hash}</code></p>
 {!info.contract?<p>Contract not configured. Deploy ReportRegistry on Base Sepolia and set BASE_ATTESTATION_CONTRACT on the server.</p>:<>
 <p>Registry · <code>{info.contract}</code></p>
 <Button variant="soft" disabled={busy} onClick={()=>action(connect)}>{account?'Reconnect wallet':'Connect EVM wallet'}</Button>
 {account&&<><p>Signer · <code>{account}</code></p><Button disabled={busy} onClick={()=>action(send)}>Attest on Base Sepolia</Button></>}
 <label>Transaction hash<input value={tx} onChange={e=>setTx(e.target.value)} placeholder="0x…" pattern="0x[0-9a-fA-F]{64}"/></label>
 <Button variant="soft" disabled={busy||!/^0x[0-9a-fA-F]{64}$/.test(tx)} onClick={()=>action(verify)}>Verify receipt</Button>
 </>}</>}
 {message&&<p role="status">{message}</p>}</article>
}
