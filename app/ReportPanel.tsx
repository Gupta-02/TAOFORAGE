import {useState} from 'react'
import {Button} from './ui'
import BaseAttestation from './BaseAttestation'
import PdfPreview from './PdfPreview'

export default function ReportPanel({reports,generate,busy}:{reports:{id:number}[],generate:()=>void,busy:boolean}){
 const [selected,setSelected]=useState<number>()
 const [preview,setPreview]=useState<ArrayBuffer>()
 const [error,setError]=useState('')
 const [message,setMessage]=useState('')
 const id=selected??reports[0]?.id
 async function open(format:'json'|'pdf',view=false){
  setError('');setMessage('')
  try{
   const response=await fetch('/api/v1/reports/'+id+'?format='+format,{headers:{Authorization:sessionStorage.taotoken||'','X-Workspace-ID':sessionStorage.taoWorkspace||''}})
   if(!response.ok)throw Error('Report unavailable. Check your session and try again.')
   const blob=await response.blob()
   if(view){setPreview(await blob.arrayBuffer());return}
   const url=URL.createObjectURL(blob)
   const link=document.createElement('a')
   link.href=url
   link.download='taoforge-report-'+id+'.'+format
   link.click()
   setMessage(format.toUpperCase()+' download requested. Check your browser Downloads.')
   setTimeout(()=>URL.revokeObjectURL(url),3000)
  }catch(e){setError((e as Error).message)}
 }
 return <article><h3>Report snapshots</h3><p>Save the assessment and its latest replay and verification together.</p>
 <Button disabled={busy} onClick={generate}>Generate report snapshot</Button>
 {!!reports.length&&<>
 <select aria-label="Saved report" value={id} onChange={e=>{setSelected(+e.target.value);setPreview(undefined)}}>{reports.map(report=><option key={report.id} value={report.id}>Snapshot #{report.id}</option>)}</select>
 <div className="actions"><Button variant="soft" onClick={()=>open('pdf',true)}>View PDF</Button><Button variant="soft" onClick={()=>open('pdf')}>Download PDF</Button><Button variant="soft" onClick={()=>open('json')}>Download JSON</Button></div>
 </>}
 {preview&&<PdfPreview data={preview}/>}
 {message&&<p role="status">{message}</p>}
 {error&&<p role="alert">{error}</p>}
 {id!==undefined&&reports.some(r=>r.id===id)&&<BaseAttestation key={id} report={id}/>}
 </article>
}
