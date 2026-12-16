import {test} from 'node:test'
import assert from 'node:assert/strict'
import {createVM} from '@ethereumjs/vm'
import {createCustomCommon,Mainnet,Hardfork} from '@ethereumjs/common'
import {createAddressFromString,hexToBytes,bytesToHex} from '@ethereumjs/util'
import fs from 'node:fs'
const artifact=JSON.parse(fs.readFileSync('artifacts/ReportRegistry.json','utf8'))
const alice=createAddressFromString('0x'+'11'.repeat(20))
const bob=createAddressFromString('0x'+'22'.repeat(20))
async function deploy(chainId) {
 const vm=await createVM({common:createCustomCommon({chainId},Mainnet,{hardfork:Hardfork.Cancun})})
 const result=await vm.evm.runCall({caller:alice,data:hexToBytes(artifact.bytecode),gasLimit:5000000n})
 return {vm,result}
}
test('wrong network rejects deployment',async()=>{
 const {result}=await deploy(1)
 assert.equal(result.execResult.exceptionError?.error,'revert')
})
test('Base Sepolia registry enforces non-empty unique hashes per signer and emits matching events',async()=>{
 const {vm,result}=await deploy(84532)
 assert.equal(result.execResult.exceptionError,undefined)
 const to=result.createdAddress
 assert.ok(to)
 const call=async(caller,word)=> (await vm.evm.runCall({caller,to,gasLimit:500000n,data:hexToBytes('0x23c3617f'+word.repeat(32))})).execResult
 assert.equal((await call(alice,'00')).exceptionError?.error,'revert')
 const first=await call(alice,'ab')
 assert.equal(first.exceptionError,undefined)
 assert.deepEqual(first.logs[0][1].map(x=>bytesToHex(x)),[
 '0xc2a1098cd108b2b90a21eda618b06f969ae8ec410f1f6a7597efbb8d57d5a489','0x'+'ab'.repeat(32),'0x'+'00'.repeat(12)+'11'.repeat(20)])
 assert.equal((await call(alice,'ab')).exceptionError?.error,'revert')
 assert.equal((await call(bob,'ab')).exceptionError,undefined)
})
