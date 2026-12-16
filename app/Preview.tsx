import {useState} from 'react'
import {LayoutDashboard,Boxes,FlaskConical,ClipboardList,ShieldAlert,History,ChartColumn,ShieldCheck,FileText,Plug,Settings,ChevronDown,ArrowUpRight,CheckCircle2} from 'lucide-react'
import {Brand} from './ui'
export const pages=['Overview','Subnet Explorer','ForgeLab','Assessments','Vulnerabilities','Replay Engine','Impact Analysis','Fix Verification','Reports','Integrations','Settings']
export const icons=[LayoutDashboard,Boxes,FlaskConical,ClipboardList,ShieldAlert,History,ChartColumn,ShieldCheck,FileText,Plug,Settings]
function Landscape(){
 return <svg className="landscape" viewBox="0 0 1200 500" preserveAspectRatio="none" aria-hidden shapeRendering="crispEdges">
 <defs><linearGradient id="sky" x2="0" y2="1"><stop stopColor="#38ceef"/><stop offset=".42" stopColor="#d7fbff"/></linearGradient>
 <g id="pine"><path d="M-2 0h4v7h4v7h4v5H6v5h6v6h4v6H9v5h6v6h6v7H3v10h-6V54h-18v-7h6v-6h6v-5h-7v-6h4v-6h6v-5h-4v-5h4V7h4z"/></g></defs>
 <path fill="url(#sky)" d="M0 0h1200v500H0z"/>
 {Array.from({length:52},(_,i)=><path key={i} fill={['#d52b32','#f05b3e','#187cde','#31ad62','#ffe766','#ff9d4b','#fc6267'][i%7]} opacity={i%3?.65:1} transform={'translate('+i*23+' '+(9+i*47%94)+')'} d={i%5?'M0 0h3v3H0z':'M0 0h3v4h4v3H3v4H0V7h-4V4h4z'}/>)}
 {[60,350,815,1100].map((x,i)=><path key={x} transform={'translate('+x+' '+(16+i*17%33)+')'} fill="#fff" opacity=".78" d="M0 18h12v-6h10V5h12V0h21v6h9v7h14v5h15v5H0z"/>)}
 {[0,1,2].map((j)=><g key={j} fill={['#82de81','#25ae91','#126478'][j]}>{Array.from({length:150},(_,i)=>{const y=8*Math.round(3+j*6+Math.min(i,150-i,40)*.36+Math.sin(i*.27+j)*2+Math.cos(i*.81)*.7);return <rect key={i} x={i*8} y={y} width="8" height="500"/>})}</g>)}
 {[0,1].map(i=><g key={i} transform={i?'translate(1200 0) scale(-1 1)':''}>{Array.from({length:28},(_,k)=><use key={k} href="#pine" fill={k<12?'#166177':'#073b51'} transform={'translate('+(k*29%126)+' '+(42+k*13+k*31%54)+') scale('+(1+k%3*.45)+')'}/>)}</g>)}
 </svg>
}
export default function Preview({open}:{open:(section?:number)=>void}){
 const [tab,set]=useState(0)
 const data=[[68,82,74,56,88,70,61,76],[6,2,4,8,1,5,7,3],[11.8,14.3,12.9,9.7,15.3,12.2,10.6,13.2]][tab]
 const after=[[96,82,74,56,88,70,61,76],[1,3,5,8,2,6,7,4],[15.9,13.6,12.3,9.3,14.6,11.6,10.1,12.6]][tab]
 return <section id="product" className="scene"><Landscape/><div className="window">
 <div className="bar"><div><i/><i/><i/></div><span>taoforge / forgelab</span><small>Interactive demo</small></div>
 <div className="split"><aside><Brand/>{pages.slice(0,9).map((p,i)=>{const Icon=icons[i];return <button key={p} className={i===2?'chosen':''} onClick={()=>open(i)}><Icon size={16}/>{p}</button>})}</aside>
 <div className="desk"><div className="row"><h3>Adversarial assessment</h3><span className="status"><CheckCircle2 size={14}/>Completed</span></div>
 <div className="meta">SN 01 · Local simulation <span> / </span> Cached response</div>
 <div className="panels"><article><div className="row"><strong>{['Score comparison','Miner rankings','Proposed weights'][tab]}</strong><label className="select"><select aria-label="Preview metric" value={tab} onChange={e=>set(+e.target.value)}>{['Scores','Rank','Weight'].map((x,i)=><option key={x} value={i}>{x}</option>)}</select><ChevronDown size={13}/></label></div>
 <div className="legend">Baseline <b/> Adversarial</div>
 <div className="bars">{data.map((v,i)=><div key={i} title={v+' → '+after[i]}><i style={{height:v*[1,11,5][tab]+'%'}}/><i style={{height:after[i]*[1,11,5][tab]+'%'}}/><small>M0{i+1}</small></div>)}</div></article>
 <article><strong>Findings</strong><h4><ShieldAlert size={18}/> Score inflation</h4><p>Miner 01 rose from rank 6 to 1 with unchanged output quality.</p><button onClick={()=>open()}>Open ForgeLab <ArrowUpRight size={16}/></button></article></div></div></div></div></section>
}
