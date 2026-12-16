import {ArrowRight} from 'lucide-react'
import {Button,Forge} from './ui'

const colors=['#f7424d','#ff9337','#ffd249','#62d676','#35b9ff','#4f55d6','#a558ee']
const milestones=['Baseline saved','Scores compared','Replay matched','Fix verified']
export function PixelTrail(){
 return <figure className="pixel-trail" aria-label="Four stages of a sample ForgeLab assessment">
  {milestones.map((label,i)=><div className="trail-step" key={label} style={{'--step':i,'--sprite':colors[i],'--ledge':['#28bc54','#9cdb1c','#69cd30','#11ad60'][i]} as React.CSSProperties}><div><Forge/><span>{label}</span></div></div>)}
 </figure>
}

export function ForgeFinale({open}:{open:()=>void}){
 return <section className="forge-finale">
  <div className="finale-copy"><h2>Run your first assessment.</h2><p>Compare a baseline, replay a result, and check a fix. ForgeLab is free to try.</p><div className="actions"><Button variant="ink" onClick={open}>Start Testing <ArrowRight size={18}/></Button><a className="btn soft" href="#docs">Quick-start guide</a></div></div>
  <div className="forge-valley" aria-hidden="true">
   {[0,1,2].map((ridge)=><div className={'forge-ridge ridge-'+ridge} key={ridge}/>)}
   {colors.map((color,i)=><div className="valley-sprite" key={color} style={{left:(6+i*14.4)+'%',bottom:(15+i*13%40)+'%',color}}><Forge/><i/></div>)}
  </div>
 </section>
}

