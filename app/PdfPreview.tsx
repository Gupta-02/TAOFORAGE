'use client'

import {useEffect,useRef,useState} from 'react'
import type {PDFDocumentProxy} from 'pdfjs-dist'

export default function PdfPreview({data}:{data:ArrayBuffer}){
 const canvas=useRef<HTMLCanvasElement>(null)
 const [pageNumber,setPageNumber]=useState(1)
 const [pageCount,setPageCount]=useState(0)
 const [zoom,setZoom]=useState(1)
 const [document,setDocument]=useState<PDFDocumentProxy>()
 const [error,setError]=useState('')
 const [loading,setLoading]=useState(true)

 useEffect(()=>{
  let cancelled=false
  let task:{promise:Promise<PDFDocumentProxy>,destroy:()=>Promise<void>}|undefined
  async function load(){
   const pdfjs=await import('pdfjs-dist')
   if(!pdfjs.GlobalWorkerOptions.workerPort)pdfjs.GlobalWorkerOptions.workerPort=new Worker(
    new URL('pdfjs-dist/build/pdf.worker.min.mjs',import.meta.url),{type:'module'})
   task=pdfjs.getDocument({data:new Uint8Array(data.slice(0))})
   const pdf=await task.promise
   if(cancelled)return
   setDocument(pdf)
   setPageCount(pdf.numPages)
  }
  load().catch(reason=>{if(!cancelled){setError(String(reason));setLoading(false)}})
  return ()=>{cancelled=true;void task?.destroy()}
 },[data])

 useEffect(()=>{
  if(!document)return
  let cancelled=false
  let renderTask:{cancel:()=>void}|undefined
  setLoading(true);setError('')
  async function render(){
   const page=await document.getPage(Math.min(pageNumber,document.numPages))
   if(cancelled)return
   const target=canvas.current
   if(!target)throw Error('PDF canvas unavailable')
   const width=target.parentElement?.clientWidth||600
   const initial=page.getViewport({scale:1})
   const viewport=page.getViewport({scale:Math.min(2,width/initial.width)*zoom})
   const pixels=Math.min(window.devicePixelRatio||1,2)
   target.width=Math.ceil(viewport.width*pixels)
   target.height=Math.ceil(viewport.height*pixels)
   target.style.width=Math.ceil(viewport.width)+'px'
   target.style.height=Math.ceil(viewport.height)+'px'
   const context=target.getContext('2d')
   if(!context)throw Error('PDF canvas unavailable')
   const rendering=page.render({canvas:target,canvasContext:context,viewport,
    transform:[pixels,0,0,pixels,0,0]})
   renderTask=rendering
   await rendering.promise
   if(!cancelled)setLoading(false)
  }
  render().catch(reason=>{if(!cancelled){setError(String(reason));setLoading(false)}})
  return ()=>{cancelled=true;renderTask?.cancel()}
 },[document,pageNumber,zoom])

 return <div className="pdf-preview" aria-label="Assessment PDF preview">
  <div className="row"><strong>PDF preview</strong><div className="actions">
   <button type="button" aria-label="Zoom out PDF" disabled={loading||zoom<=1} onClick={()=>setZoom(value=>Math.max(1,value-.5))}>−</button>
   <span>{Math.round(zoom*100)}%</span>
   <button type="button" aria-label="Zoom in PDF" disabled={loading||zoom>=3} onClick={()=>setZoom(value=>Math.min(3,value+.5))}>＋</button>
   {pageCount>1&&<>
   <button type="button" disabled={loading||pageNumber<=1} onClick={()=>setPageNumber(value=>value-1)}>Previous page</button>
   <span>Page {pageNumber} of {pageCount}</span>
   <button type="button" disabled={loading||pageNumber>=pageCount} onClick={()=>setPageNumber(value=>value+1)}>Next page</button>
   </>}
  </div></div>
  {loading&&<p role="status">Rendering PDF…</p>}
  {error&&<p role="alert">PDF preview failed: {error}. Use Download PDF to open it in your browser.</p>}
  <div className="pdf-page-scroll"><canvas ref={canvas} role="img" aria-label={`Assessment PDF page ${pageNumber}`} /></div>
 </div>
}
