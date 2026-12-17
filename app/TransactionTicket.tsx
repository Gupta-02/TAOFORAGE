'use client'
import {useMemo} from 'react'
import {Download,ExternalLink,Printer,ArrowRight} from 'lucide-react'
import {Button} from './ui'
type Props={from:string;to:string;amount:string;hash:string;block:string;network:string;events:string[]}
const short=(v:string)=>v.length>18?v.slice(0,10)+'…'+v.slice(-8):v
export default function TransactionTicket({from,to,amount,hash,block,network,events}:Props){
 const serial=useMemo(()=>`TF-${hash.slice(2,10).toUpperCase()}`,[hash])
 const explorer=`https://testnet.explorer.opentensor.ai/#/extrinsic/${hash}`
 const downloadSvg=()=>{
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="620"><rect width="1400" height="620" rx="24" fill="#f3ebdd"/><rect x="24" y="24" width="1352" height="572" rx="16" fill="none" stroke="#a68a55" stroke-width="3"/><path stroke="#8d2929" stroke-width="8" d="M70 120h1260M70 500h1260"/><text x="80" y="82" font-family="Georgia" font-size="28" fill="#8d2929" letter-spacing="6">TAOFORGE</text><text x="80" y="180" font-family="Georgia" font-size="42" fill="#24211c">ON-CHAIN TRANSACTION CERTIFICATE</text><text x="80" y="230" font-family="monospace" font-size="22" fill="#716858">PROOF OF EXECUTION · ${serial}</text><text x="80" y="300" font-family="monospace" font-size="25" fill="#24211c">TRANSFER  ${amount} TAO</text><text x="80" y="350" font-family="monospace" font-size="18" fill="#716858">FROM  ${short(from)}</text><text x="80" y="385" font-family="monospace" font-size="18" fill="#716858">TO    ${short(to)}</text><text x="80" y="440" font-family="monospace" font-size="18" fill="#716858">${network} · FINALIZED · BLOCK ${short(block)}</text><text x="80" y="480" font-family="monospace" font-size="15" fill="#716858">${hash}</text><text x="1110" y="350" font-family="Georgia" font-size="25" fill="#8d2929" transform="rotate(-12 1110 350)">VERIFIED</text><text x="1110" y="560" font-family="monospace" font-size="18" fill="#716858">${serial}</text></svg>`
  const blob=new Blob([svg],{type:'image/svg+xml'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=`${serial}.svg`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
 }
 return <section className="transaction-ticket compact-ticket" aria-label="Verified transaction ticket">
  <div className="ticket-main"><div className="ticket-heading"><div><p className="ticket-kicker">TAOFORGE · VERIFIED RECEIPT</p><h3>Testnet transfer</h3></div><span className="ticket-status">FINALIZED</span></div><p className="ticket-serial">Certificate {serial}</p><div className="ticket-amount"><small>SETTLED VALUE</small><strong>{amount}</strong> <span>TAO</span></div><dl><dt>Network</dt><dd>{network}</dd><dt>From</dt><dd>{short(from)}</dd><dt>To</dt><dd>{short(to)}</dd><dt>Block</dt><dd>{short(block)}</dd><dt>Status</dt><dd className="ticket-verified">DISPATCH SUCCESS</dd><dt>Extrinsic</dt><dd>{short(hash)}</dd></dl><p className="ticket-events">{events.join(' · ')}</p></div>
  <aside className="ticket-stub"><div className="ticket-seal">τ</div><strong>TAOFORGE</strong><span>VERIFIED</span><b>{serial}</b><small>{network}</small><a href={explorer} target="_blank" rel="noreferrer"><ExternalLink size={14}/> Open explorer</a></aside>
  <div className="ticket-actions"><Button onClick={()=>window.print()}><Printer size={16}/> Print</Button><Button variant="soft" onClick={downloadSvg}><Download size={16}/> Download SVG</Button><a className="btn soft" href="/workspace/ticket-vault"><ArrowRight size={16}/> Ticket Vault</a><a className="btn soft" href={`/workspace/forgelab?receipt=${encodeURIComponent(hash)}`}>Run ForgeLab checks <ArrowRight size={16}/></a><a className="btn soft" href="/workspace/overview">Dashboard</a></div>
 </section>
}
