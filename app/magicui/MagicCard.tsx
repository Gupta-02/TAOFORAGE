'use client'

// Adapted from Magic UI Magic Card: https://magicui.design/docs/components/magic-card
import type {PointerEvent,ReactNode} from 'react'
import {motion,useMotionTemplate,useMotionValue} from 'motion/react'

export function MagicCard({children,className=''}:{children:ReactNode;className?:string}){
 const x=useMotionValue(-320),y=useMotionValue(-320)
 const background=useMotionTemplate`linear-gradient(var(--surface),var(--surface)) padding-box, radial-gradient(190px circle at ${x}px ${y}px,#b91c24,#f97316,var(--border) 100%) border-box`
 function move(event:PointerEvent<HTMLDivElement>){
  const bounds=event.currentTarget.getBoundingClientRect()
  x.set(event.clientX-bounds.left);y.set(event.clientY-bounds.top)
 }
 return <motion.div className={`magic-card ${className}`} style={{background}}
  onPointerMove={move} onPointerLeave={()=>{x.set(-320);y.set(-320)}}>{children}</motion.div>
}
