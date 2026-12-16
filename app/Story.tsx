import {useState} from 'react'
import {ArrowRight,Check,FlaskConical,ChartNoAxesCombined,Repeat2,ShieldCheck,FileText,Boxes} from 'lucide-react'
import {Button} from './ui'
import {PixelTrail} from './PixelScenes'

const workflows=[
 {icon:FlaskConical,title:'Run a simulation',color:'#037f85',text:'Compare honest and observed scores across eight synthetic miners.',rows:['Honest baseline · 68','Fixture observation · 96','Difference · +28 points']},
 {icon:Repeat2,title:'Replay the result',color:'#235ab4',text:'Run the saved configuration again and check whether every result matches.',rows:['Adapter · Local simulation v1','Fixture · Cached response','Replay · Outputs match']},
 {icon:ShieldCheck,title:'Verify a fix',color:'#c42d3d',text:'Cap the score at measured quality and compare the result with your original run.',rows:['Original excess · +28 points','Mitigated excess · 0 points','Verification · Passed on this fixture']},
]
const tools=[
 [Boxes,'Subnet Explorer','Register a local subnet and version its scoring model.'],
 [FlaskConical,'ForgeLab','Set a baseline and choose a simulation fixture.'],
 [ChartNoAxesCombined,'Impact Analysis','Compare scores, ranks and proposed shares.'],
 [Repeat2,'Replay Engine','Recalculate a saved run from the same inputs.'],
 [ShieldCheck,'Fix Verification','Check a mitigation against the original fixture.'],
 [FileText,'Reports','Download a technical report or export JSON evidence.'],
] as const

export default function Story({open}:{open:()=>void}){
 const [active,setActive]=useState(0)
 const current=workflows[active]
 return <>
 <div className="format-strip"><span>Included in ForgeLab</span><b>Local simulations</b><b>JSON evidence</b><b>Technical reports</b></div>
 <div className="lower"><section id="research" className="statement"><p className="section-label">Why TaoForge</p><h2>A higher score doesn’t always mean better work. <span>Find out what changed.</span></h2><p>When a validator rewards a stale answer as if it were fresh, the rankings can change even though the work hasn’t improved. Examine the difference in a controlled simulation.</p></section>
 <section id="solutions"><h2>Follow a score from baseline to fix.</h2><div className="grid gap-4 md:grid-cols-3">{tools.map(([Icon,title,copy])=><article key={title}><Icon/><h3>{title}</h3><p>{copy}</p></article>)}</div></section>
 <section className="workflow-section"><div><h2>See what a run records.</h2><div className="workflow-controls" role="group" aria-label="Example workflow">{workflows.map(({title,icon:Icon},i)=><button key={title} aria-pressed={active===i} onClick={()=>setActive(i)}><Icon size={20}/>{title}</button>)}</div><p>{current.text}</p></div>
 <article className="workflow-demo" style={{'--workflow-color':current.color} as React.CSSProperties} aria-live="polite"><small>Synthetic example · Miner 01</small><h3>{current.title}</h3>{current.rows.map(row=><div key={row}><Check size={18}/>{row}</div>)}</article></section>
 <section id="free" className="free-section"><div><p className="section-label">Wallet-powered workspace</p><h2>Start testing for $0.</h2><p>Connect a TaoStats wallet to run reproducible ForgeLab assessments and keep your verified transaction history together.</p><Button onClick={open}>Start Testing <ArrowRight size={18}/></Button></div><ul>{['Baseline and fixture testing','Score, rank and share comparisons','Replay and mitigation checks','Downloadable reports and evidence'].map(item=><li key={item}><Check size={19}/>{item}</li>)}</ul></section></div>
 <PixelTrail/>
 <div className="lower"><section id="docs"><h2>Run your first assessment.</h2><ol className="steps">{[['Open ForgeLab','Choose Local simulation v1 and run the honest baseline.'],['Compare observations','Use the cached response fixture and review the score and rank changes.'],['Verify and export','Apply the quality cap in Fix Verification, then download a report.']].map(([title,body],i)=><li key={title}><b>{i+1}</b><div><h3>{title}</h3><p>{body}</p></div></li>)}</ol><Button variant="soft" onClick={open}>Open ForgeLab <ArrowRight size={18}/></Button></section></div>
 </>
}
