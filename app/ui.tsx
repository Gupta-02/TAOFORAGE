import Image from 'next/image'
import {cva} from 'class-variance-authority'
import {Monitor,Sun,Moon} from 'lucide-react'
import {useEffect,useState} from 'react'
const variants=cva('btn',{variants:{variant:{primary:'primary',soft:'soft',ink:'ink'}}})
export function Button({variant='primary',...props}:React.ComponentProps<'button'>&{variant?:'primary'|'soft'|'ink'}){
 return <button {...props} className={variants({variant,className:props.className})}/>
}
export function Theme(){
 const [mode,set]=useState('light')
 useEffect(()=>{const update=()=>set(localStorage.mode||'light'); update();window.addEventListener('theme',update); return ()=>window.removeEventListener('theme',update)},[])
 return <div className="theme">{[Sun,Moon,Monitor].map((Icon,i)=>{const m=['light','dark','system'][i];return <button key={m} aria-label={m} title={m} aria-pressed={mode===m} onClick={()=>{document.documentElement.dataset.mode=localStorage.mode=m;window.dispatchEvent(new Event('theme'))}}><Icon size={16}/></button>})}</div>
}
export function Forge(){
 return <svg viewBox="0 0 24 24" fill="currentColor" shapeRendering="crispEdges" aria-hidden="true">
  <path d="M11 0h2v3h-2zM17 2h3v2h-3zM4 3h2v2H4z"/>
  <path fillRule="evenodd" d="M9 5h7v2h4v3h4v3h-3v5h-3v3H6v-3H3v-5H0v-3h4V7h5zm-2 6v4h2v-4zm8 0v4h2v-4zm-5 6v2h4v-2z"/>
 </svg>
}
export function Brand(){return <a href="/" className="brand"><Image src="/icon.svg" alt="" width={30} height={30} unoptimized/>TaoForge</a>}
