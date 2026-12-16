const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const solc = require('solc')

test('registry compiles and ABI matches the API', () => {
  const source = fs.readFileSync('contracts/ReportRegistry.sol','utf8')
  const output = JSON.parse(solc.compile(JSON.stringify({
    language:'Solidity', sources:{'ReportRegistry.sol':{content:source}},
    settings:{outputSelection:{'*':{'*':['abi','evm.bytecode.object','evm.methodIdentifiers']}}}
  })))
  assert.deepEqual((output.errors||[]).filter(e=>e.severity==='error'),[])
  const contract=output.contracts['ReportRegistry.sol'].ReportRegistry
  assert.ok(contract.evm.bytecode.object.length)
  assert.equal(contract.evm.methodIdentifiers['attest(bytes32)'],'23c3617f')
  const event=contract.abi.find(e=>e.type==='event'&&e.name==='ReportAttested')
  assert.deepEqual(event.inputs.map(i=>[i.type,i.indexed]),[['bytes32',true],['address',true]])
})
