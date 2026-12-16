'use client'

// Adapted from Magic UI Border Beam: https://magicui.design/docs/components/border-beam
import type {CSSProperties} from 'react'
import {motion,useReducedMotion} from 'motion/react'

export function BorderBeam({duration=8,size=100,colorFrom='#b91c24',colorTo='#f97316',borderWidth=2}:{
 duration?:number;size?:number;colorFrom?:string;colorTo?:string;borderWidth?:number
}){
 const reduced=useReducedMotion()
 return <div aria-hidden="true" className="magic-border-beam" style={{'--beam-width':`${borderWidth}px`} as CSSProperties}>
  <motion.div className="magic-border-beam-light"
   style={{width:size,height:size,offsetPath:`rect(0 auto auto 0 round ${size}px)`,
    background:`linear-gradient(90deg,transparent,${colorFrom},${colorTo},transparent)`}}
   initial={{offsetDistance:'0%'}}
   animate={reduced?{offsetDistance:'18%'}:{offsetDistance:['0%','100%']}}
   transition={reduced?undefined:{repeat:Infinity,ease:'linear',duration}}/>
 </div>
}
