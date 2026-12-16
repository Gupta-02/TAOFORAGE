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
   let unsub:()=>void
   tx.signAndSend(from,{signer:injector.signer},async result=>{
    onStatus?.(result.status.type)
    if(result.status.isInBlock)onStatus?.(`Included in ${result.status.asInBlock.toHex()}`)
    if(!result.status.isFinalized)return
    const events=result.events.map(({event})=>event.toHuman().method as string)
    const hash=result.txHash.toHex(),block=result.status.asFinalized.toHex()
    try{unsub?.();await api.disconnect();resolve({hash,status:'finalized',block,events})}catch(error){reject(error)}
   }).catch(async error=>{await api.disconnect();reject(error)})
  })
 }catch(error){await api.disconnect();throw error}
}
