import {useEffect,useRef} from 'react'

export default function TrackingForge(){
 const icon=useRef<SVGSVGElement>(null)
 const eyes=useRef<SVGGElement>(null)
 useEffect(()=>{
  const reduceMotion=window.matchMedia('(prefers-reduced-motion: reduce)')
  let frame=0
  const reset=()=>{
   cancelAnimationFrame(frame)
   eyes.current?.removeAttribute('transform')
  }
  const move=(event:PointerEvent)=>{
   if(event.pointerType!=='mouse'||reduceMotion.matches)return
   cancelAnimationFrame(frame)
   frame=requestAnimationFrame(()=>{
    const bounds=icon.current?.getBoundingClientRect()
    if(!bounds||bounds.bottom<0||bounds.top>innerHeight)return
    const x=event.clientX-bounds.left-bounds.width/2
    const y=event.clientY-bounds.top-bounds.height/2
    const scale=Math.max(Math.hypot(x,y),22)
    eyes.current?.setAttribute('transform',`translate(${Math.round(2*x/scale)} ${Math.round(1.5*y/scale)})`)
   })
  }
  window.addEventListener('pointermove',move,{passive:true})
  document.documentElement.addEventListener('pointerleave',reset)
  window.addEventListener('blur',reset)
  reduceMotion.addEventListener('change',reset)
  return ()=>{
   reset()
   window.removeEventListener('pointermove',move)
   document.documentElement.removeEventListener('pointerleave',reset)
   window.removeEventListener('blur',reset)
   reduceMotion.removeEventListener('change',reset)
  }
 },[])
 return <svg ref={icon} viewBox="0 0 24 24" fill="currentColor" shapeRendering="crispEdges" aria-hidden="true">
  <path d="M11 0h2v3h-2zM17 2h3v2h-3zM4 3h2v2H4z"/>
  <path d="M9 5h7v2h4v3h4v3h-3v5h-3v3H6v-3H3v-5H0v-3h4V7h5z"/>
  <g ref={eyes} fill="white"><path d="M7 11h2v4H7zm8 0h2v4h-2z"/></g>
  <path fill="white" d="M10 17h4v1h-4z"/>
 </svg>
}
