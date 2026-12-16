import {useEffect,useState} from 'react'
import {Button} from './ui'
import BaseAttestation from './BaseAttestation'

export default function ReportPanel({reports,generate,busy}:{reports:{id:number}[],generate:()=>void,busy:boolean}){
 const [selected,setSelected]=useState<number>()
 const [preview,setPreview]=useState('')
 const [error,setError]=useState('')
 const id=selected??reports[0]?.id
 useEffect(()=>{
  return ()=>{if(preview)URL.revokeObjectURL(preview)}
 },[preview])
 async function open(format:'json'|'pdf',view=false){
  setError('')
  try{
   const response=await fetch('/api/v1/reports/'+id+'?format='+format,{headers:{Authorization:sessionStorage.taotoken||'','X-Workspace-ID':sessionStorage.taoWorkspace||''}})
   if(!response.ok)throw Error('Report unavailable. Check your session and try again.')
   const url=URL.createObjectURL(await response.blob())
   if(view){setPreview(url);return}
   const link=document.createElement('a')
   link.href=url
   link.download='taoforge-report-'+id+'.'+format
   link.click()
   setTimeout(()=>URL.revokeObjectURL(url),3000)
  }catch(e){setError((e as Error).message)}
 }
 return <article><h3>Report snapshots</h3><p>Save the assessment and its latest replay and verification together.</p>
 <Button disabled={busy} onClick={generate}>Generate report snapshot</Button>
 {!!reports.length&&<>
 <select aria-label="Saved report" value={id} onChange={e=>{setSelected(+e.target.value);setPreview('')}}>{reports.map(report=><option key={report.id} value={report.id}>Snapshot #{report.id}</option>)}</select>
 <div className="actions"><Button variant="soft" onClick={()=>open('pdf',true)}>View PDF</Button><Button variant="soft" onClick={()=>open('pdf')}>Download PDF</Button><Button variant="soft" onClick={()=>open('json')}>Download JSON</Button></div>
 </>}
 {preview&&<iframe className="report-preview" title="Assessment PDF" src={preview}/>}
 {error&&<p role="alert">{error}</p>}
 {id!==undefined&&reports.some(r=>r.id===id)&&<BaseAttestation key={id} report={id}/>}
 </article>
}
