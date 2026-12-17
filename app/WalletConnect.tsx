'use client'

import {useEffect,useState} from 'react'
import {Button} from './ui'
import {BITTENSOR_TESTNET,transferTestnet} from './bittensor'
import TransactionTicket from './TransactionTicket'

export type WalletProvider = {
 request(input:{method:string,params?:unknown[]}):Promise<unknown>
 on?:(event:string,listener:(...args:any[])=>void)=>void
 removeListener?:(event:string,listener:(...args:any[])=>void)=>void
}
type InjectedProvider = WalletProvider & {
 providers?:InjectedProvider[]
 isMetaMask?:boolean
 isPhantom?:boolean
 isCoinbaseWallet?:boolean
 isRabby?:boolean
}
type Wallet = {id:string,name:string,provider:WalletProvider}
type NativeWallet = {
 enable(name:string):Promise<{
  accounts:{get():Promise<{address:string,name?:string}[]>,subscribe?:(listener:(accounts:{address:string}[])=>void)=>Promise<()=>void>|(()=>void)},
  signer:{signRaw?:(input:{address:string,data:string,type:'bytes'})=>Promise<{signature:string}>}
 }>
}
type NativeSession=Awaited<ReturnType<NativeWallet['enable']>>
type Announcement = {info:{uuid:string,name:string},provider:WalletProvider}

// Keep the hackathon flow focused on the TaoStats wallet provider exposed in
// this browser. Other injected wallets are intentionally not shown here.
const isTaoStats=(name:string)=>/taostats/i.test(name)

let selectedProvider:WalletProvider|undefined
let nativeUnsubscribe:(()=>void)|undefined

export function watchWalletAccount(account:string,changed:()=>void){
 let active=true
 const onChange=()=>{if(active)changed()}
 window.addEventListener('taoforge:native-account-change',onChange)
 let provider=account.startsWith('wallet.')?selectedProvider:undefined
 if(account.startsWith('wallet.')&&!provider){
  const uuid=sessionStorage.getItem('taoProvider')
  const found=(event:Event)=>{
   const detail=(event as CustomEvent<Announcement>).detail
   if(uuid&&detail?.info?.uuid===uuid)provider=detail.provider
  }
  window.addEventListener('eip6963:announceProvider',found)
  window.dispatchEvent(new Event('eip6963:requestProvider'))
  window.removeEventListener('eip6963:announceProvider',found)
  if(!provider&&uuid?.startsWith('injected-'))provider=connectedProvider()
  selectedProvider=provider
  if(!provider)queueMicrotask(onChange)
 }
 if(account.startsWith('bittensor.')&&!nativeUnsubscribe){
  const name=sessionStorage.getItem('taoNative')||''
  const wallet=(window as Window & {injectedWeb3?:Record<string,NativeWallet>}).injectedWeb3?.[name]
  if(!wallet)queueMicrotask(onChange)
  else void wallet.enable('TaoForge').then(async session=>{
   const check=(values:{address:string}[])=>{if(!values.some(v=>'bittensor.'+v.address===account))onChange()}
   check(await session.accounts.get())
   if(!active)return
   const stop=await session.accounts.subscribe?.(check)
   if(active)nativeUnsubscribe=stop
   else stop?.()
  }).catch(onChange)
 }
 const accounts=(values:unknown)=>{
  if(!Array.isArray(values)||String(values[0]||'').toLowerCase()!==account.slice(7).toLowerCase())onChange()
 }
 const chainChanged=()=>{window.dispatchEvent(new Event('taoforge:chain-changed'));provider?.request({method:'eth_accounts'}).then(accounts).catch(onChange)}
 provider?.on?.('chainChanged',chainChanged)
 provider?.on?.('accountsChanged',accounts)
 provider?.on?.('disconnect',onChange)
 if(provider)provider.request({method:'eth_accounts'}).then(accounts).catch(onChange)
 return ()=>{
  active=false
  provider?.removeListener?.('chainChanged',chainChanged)
  window.removeEventListener('taoforge:native-account-change',onChange)
  provider?.removeListener?.('accountsChanged',accounts)
  provider?.removeListener?.('disconnect',onChange)
 }
}

export function clearWalletConnection(){
 sessionStorage.removeItem('taoProvider');sessionStorage.removeItem('taoNative')
 selectedProvider=undefined
 nativeUnsubscribe?.();nativeUnsubscribe=undefined
}

export function connectedProvider(){
 return selectedProvider ?? (window as Window & {ethereum?:WalletProvider}).ethereum
}

async function walletRequest(path:string,body:object){
 const response=await fetch('/api/v1/wallet/'+path,{
  method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),
 })
 const data=await response.json().catch(()=>null)
 if(!response.ok)throw new Error(typeof data?.detail==='string'?data.detail:'Wallet service unavailable.')
 return data
}

export default function WalletConnect({onConnected}:{onConnected:(token:string)=>void}){
 const [wallets,setWallets]=useState<Wallet[]>([])
 const [injected,setInjected]=useState<Wallet[]>([])
 const [nativeWallets,setNativeWallets]=useState<Record<string,NativeWallet>>({})
 const [nativeSession,setNativeSession]=useState<NativeSession>()
 const [nativeAccounts,setNativeAccounts]=useState<{address:string,name?:string}[]>([])
 const [busy,setBusy]=useState(false)
 const [error,setError]=useState('')
 const [destination,setDestination]=useState('')
 const [amount,setAmount]=useState('')
 const [transferStatus,setTransferStatus]=useState('')
 const [transferResult,setTransferResult]=useState<{hash:string;block:string;events:string[]}>()
 useEffect(()=>{
  function announced(event:Event){
   const detail=(event as CustomEvent<Announcement>).detail
   if(!detail?.info?.uuid||!detail.info.name||typeof detail.provider?.request!=='function')return
   const {info,provider}=detail
   setWallets(current=>current.some(wallet=>wallet.id===info.uuid)?current:
    [...current,{id:info.uuid,name:info.name,provider}])
  }
  window.addEventListener('eip6963:announceProvider',announced)
  window.dispatchEvent(new Event('eip6963:requestProvider'))
  const exposed=window as Window & {ethereum?:InjectedProvider,phantom?:{ethereum?:InjectedProvider}}
  const legacy=[...(exposed.ethereum?.providers??[exposed.ethereum]),exposed.phantom?.ethereum]
  const readNative=()=>setNativeWallets(Object.fromEntries(Object.entries((window as Window & {injectedWeb3?:Record<string,NativeWallet>}).injectedWeb3??{}).filter(([name])=>isTaoStats(name))))
  readNative()
  window.addEventListener('load',readNative)
  setInjected(Array.from(new Set(legacy)).flatMap((provider,index)=>{
   if(typeof provider?.request!=='function')return []
   const name=provider===exposed.phantom?.ethereum||provider.isPhantom?'Phantom':
    provider.isCoinbaseWallet?'Coinbase Wallet':provider.isRabby?'Rabby':
    provider.isMetaMask?'MetaMask':index===0?'Browser wallet':'Browser wallet '+(index+1)
   return [{id:'injected-'+index,name,provider}]
  }))
  return ()=>{
   window.removeEventListener('eip6963:announceProvider',announced)
   window.removeEventListener('load',readNative)
  }
 },[])

 function hexMessage(message:string){
  return '0x'+Array.from(new TextEncoder().encode(message),byte=>byte.toString(16).padStart(2,'0')).join('')
 }

 async function openNative(wallet:NativeWallet,name:string){
  setBusy(true)
  setError('')
  setNativeSession(undefined)
  setNativeAccounts([])
  try{
   const {web3Enable,web3Accounts}=await import('@polkadot/extension-dapp')
   await web3Enable('TaoForge')
   const session=await wallet.enable('TaoForge')
   if(!session.signer.signRaw)throw Error('This wallet does not support message signing.')
   const accounts=(await web3Accounts()).filter(account=>/^5[1-9A-HJ-NP-Za-km-z]{46,49}$/.test(account.address)).map(account=>({address:account.address,name:account.meta.name}))
   if(!accounts.length)throw Error('Enable a Bittensor SS58 account in this wallet.')
   setNativeSession(session)
   sessionStorage.setItem('taoNative',name)
   setNativeAccounts(accounts)
  }catch(error){setError(error instanceof Error?error.message:'Wallet connection was cancelled.')}
  finally{setBusy(false)}
 }

 async function signNative(address:string){
  if(!nativeSession?.signer.signRaw)return
  setBusy(true)
  setError('')
  try{
   const challenge=await walletRequest('bittensor/challenge',{address})
   const {signature}=await nativeSession.signer.signRaw({address,data:hexMessage(challenge.message),type:'bytes'})
   const {token}=await walletRequest('bittensor/verify',{address,nonce:challenge.nonce,signature})
   selectedProvider=undefined
   nativeUnsubscribe?.()
   const unsubscribe=await nativeSession.accounts.subscribe?.(accounts=>{
    if(!accounts.some(a=>a.address===address))window.dispatchEvent(new Event('taoforge:native-account-change'))
   })
   nativeUnsubscribe=unsubscribe
   onConnected(token)
  }catch(error){setError(error instanceof Error?error.message:'Wallet signature was cancelled.')}
  finally{setBusy(false)}
 }

 async function connect(provider:WalletProvider,id:string){
  setBusy(true)
  setError('')
  try{
   const accounts=await provider.request({method:'eth_requestAccounts'})
   const address=Array.isArray(accounts)?accounts[0]:null
   if(typeof address!=='string'||!/^0x[0-9a-f]{40}$/i.test(address))throw Error('Select an EVM account in your wallet.')
   const challenge=await walletRequest('challenge',{address})
   const message=hexMessage(challenge.message)
   const signature=await provider.request({method:'personal_sign',params:[message,address]})
   if(typeof signature!=='string')throw Error('Wallet did not return a signature.')
   const {token}=await walletRequest('verify',{address,nonce:challenge.nonce,signature})
   selectedProvider=provider
   sessionStorage.setItem('taoProvider',id)
   onConnected(token)
  }catch(error){
   setError(error instanceof Error?error.message:'Wallet connection failed or was cancelled.')
  }finally{setBusy(false)}
 }

 return <section aria-label="Wallet options">
  <p>Available in this browser</p>
  {Object.keys(nativeWallets).length>0&&<div>
   <h3>Bittensor wallets</h3>
   <div className="actions">{Object.entries(nativeWallets).map(([name,wallet])=><Button variant="soft" key={name}
    disabled={busy} onClick={()=>openNative(wallet,name)}>Connect TaoStats</Button>)}</div>
   {nativeAccounts.map(account=><Button variant="soft" key={account.address} disabled={busy}
     onClick={()=>signNative(account.address)}>{account.name||'Account'} · {account.address.slice(0,6)}…{account.address.slice(-4)}</Button>)}
   {nativeAccounts.length>0?<div className="wallet-forge-cta"><h4>Use this wallet with ForgeLab</h4><p>Run a deterministic incentive-security simulation, compare miner scores, and keep the transaction receipt separate from test evidence.</p><a className="btn soft" href="/workspace/forgelab">Open ForgeLab →</a></div>:<p className="wallet-forge-hint">Select a TaoStats account above to unlock ForgeLab and the testnet transfer controls.</p>}
   {nativeAccounts.map(account=><form key={'transfer-'+account.address} className="wallet-transfer" onSubmit={async event=>{event.preventDefault();setBusy(true);setError('');setTransferResult(undefined);setTransferStatus('Preparing testnet transfer…');try{const result=await transferTestnet(account.address,destination,amount,setTransferStatus);setTransferResult(result);setTransferStatus('Finalized — receipt verified')}catch(error){setError(error instanceof Error?error.message:'Testnet transfer failed.')}finally{setBusy(false)}}}>
    <h4>TAO testnet transfer</h4><p>Network: {BITTENSOR_TESTNET}</p>
    <label>Destination SS58<input required value={destination} onChange={event=>setDestination(event.target.value)} placeholder="5…" /></label>
    <label>Amount (TAO)<input required inputMode="decimal" value={amount} onChange={event=>setAmount(event.target.value)} placeholder="0.1" /></label>
    <p>Preview: send {amount||'0'} TAO from {account.address.slice(0,8)}… to {destination?destination.slice(0,8)+'…':'destination'}.</p>
    <Button disabled={busy||!destination||!amount}>Review and open wallet</Button>
    {transferStatus&&<div className={transferResult?'receipt-confirmed':'receipt-pending'} role="status"><strong>{transferResult?'Receipt ready':'Transaction in progress'}</strong><span>{transferStatus}</span></div>}{transferResult&&<><p role="status">Finalized: {transferResult.hash}</p><TransactionTicket from={account.address} to={destination} amount={amount} hash={transferResult.hash} block={transferResult.block} network="Bittensor Testnet" events={transferResult.events}/></>}
   </form>)}
  </div>}
  {Object.keys(nativeWallets).length===0&&<p role="status">TaoStats wallet is not detected. Install or enable the TaoStats wallet extension for Bittensor testnet access.</p>}
  {busy&&<p role="status">Waiting for wallet approval…</p>}
  {error&&<p role="alert">{error}</p>}
 </section>
}
