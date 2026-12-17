import {ApiPromise,WsProvider} from '@polkadot/api'

export const BITTENSOR_TESTNET='wss://test.finney.opentensor.ai:443'
const RAO_PER_TAO=BigInt('1000000000')

export type TransferResult={hash:string,status:'finalized',block:string,events:string[]}

export async function transferTestnet(from:string,to:string,tao:string,onStatus?:(value:string)=>void):Promise<TransferResult>{
 if(!/^5[1-9A-HJ-NP-Za-km-z]{46,49}$/.test(from)||!/^5[1-9A-HJ-NP-Za-km-z]{46,49}$/.test(to))throw Error('Use valid Bittensor SS58 addresses.')
 const value=tao.trim()
 if(!/^\d+(\.\d{1,9})?$/.test(value)||Number(value)<=0)throw Error('Enter a positive TAO amount.')
 const [whole,fraction='']=value.split('.')
 const amount=BigInt(whole)*RAO_PER_TAO+BigInt((fraction+'000000000').slice(0,9))
 const api=await ApiPromise.create({provider:new WsProvider(BITTENSOR_TESTNET)})
 try{
  const {web3FromAddress}=await import('@polkadot/extension-dapp')
  const injector=await web3FromAddress(from)
  const tx=api.tx.balances.transferKeepAlive(to,amount)
  const fee=await tx.paymentInfo(from,{signer:injector.signer})
  onStatus?.(`Estimated fee: ${fee.partialFee.toHuman()}`)
  return await new Promise<TransferResult>((resolve,reject)=>{
   let unsubscribe:(()=>void)|undefined
   let settled=false
   const finish=(error?:Error,result?:TransferResult)=>{
    if(settled)return
    settled=true
    clearTimeout(timer)
    unsubscribe?.()
    void api.disconnect().finally(()=>error?reject(error):resolve(result!))
   }
   const timer=setTimeout(()=>finish(new Error('Transaction status is unknown after two minutes. Check the extrinsic in a testnet explorer before trying again.')),120000)
   tx.signAndSend(from,{signer:injector.signer},result=>{
    if(settled)return
    if(result.status.isInvalid||result.status.isDropped||result.status.isUsurped){
     finish(new Error(`Transaction ${result.status.type.toLowerCase()}. No verified receipt was issued.`))
     return
    }
    if(result.status.isInBlock)onStatus?.(`Included in ${result.status.asInBlock.toHex()}; waiting for finalization`)
    if(!result.status.isFinalized)return
    const events=result.events.map(({event})=>`${event.section}.${event.method}`)
    if(result.dispatchError||events.includes('system.ExtrinsicFailed')){
     finish(new Error(`Finalized but dispatch failed${result.dispatchError?`: ${result.dispatchError.toString()}`:''}. No ticket was issued.`))
     return
    }
    if(!events.includes('system.ExtrinsicSuccess')||!events.includes('balances.Transfer')){
     finish(new Error('Finalized extrinsic lacks verified transfer success events. No ticket was issued.'))
     return
    }
    const hash=result.txHash.toHex(),block=result.status.asFinalized.toHex()
    finish(undefined,{hash,status:'finalized',block,events})
   }).then(stop=>{if(settled)stop();else unsubscribe=stop}).catch(error=>finish(error instanceof Error?error:new Error(String(error))))
  })
 }catch(error){await api.disconnect();throw error}
}
