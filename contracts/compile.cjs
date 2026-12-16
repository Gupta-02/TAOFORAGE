const fs = require('node:fs')
const solc = require('solc')
const source = fs.readFileSync('contracts/ReportRegistry.sol', 'utf8')
const output = JSON.parse(solc.compile(JSON.stringify({
  language: 'Solidity',
  sources: { 'ReportRegistry.sol': { content: source } },
  settings: { evmVersion:'cancun', outputSelection: { '*': { '*': ['abi', 'evm.bytecode.object','evm.deployedBytecode.object'] } } }
})))
const errors = (output.errors || []).filter(error => error.severity === 'error')
if (errors.length) throw new Error(errors.map(error => error.formattedMessage).join('\n'))
const contract = output.contracts['ReportRegistry.sol'].ReportRegistry
fs.mkdirSync('artifacts', { recursive: true })
fs.writeFileSync('artifacts/ReportRegistry.json', JSON.stringify({
  compiler: solc.version(), abi: contract.abi, bytecode: '0x' + contract.evm.bytecode.object,
  runtimeSHA256:require('node:crypto').createHash('sha256').update(Buffer.from(contract.evm.deployedBytecode.object,'hex')).digest('hex')
}, null, 2))
process.stdout.write('Wrote artifacts/ReportRegistry.json\n')
