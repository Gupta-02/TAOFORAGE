import {BarChart,Bar,XAxis,YAxis,ResponsiveContainer,Tooltip,Legend} from 'recharts'
import {useState} from 'react'
import {Button} from './ui'
export type Metric={score:number,weight:number,rank:number}
export function Comparison({result,fixed}:{result:any,fixed?:any}){
 const [metric,set]=useState<keyof Metric>('score')
 const data=result.baseline.map((b:Metric,i:number)=>({name:'M'+(i+1),Baseline:b[metric],Observed:result.observed[i][metric],Fixed:fixed?.observed[i][metric]}))
 return <article><div className="row"><h3>Impact analysis</h3><select aria-label="Metric" value={metric} onChange={e=>set(e.target.value as keyof Metric)}><option value="score">Scores</option><option value="rank">Ranks</option><option value="weight">Proposed shares (%)</option></select></div>
 <div style={{height:260}}><ResponsiveContainer><BarChart data={data}><XAxis dataKey="name"/><YAxis width={38}/><Tooltip contentStyle={{background:'var(--bg)'}}/><Legend/><Bar dataKey="Baseline" fill="var(--series-baseline)"/><Bar dataKey="Observed" fill="var(--series-observed)"/>{fixed&&<Bar dataKey="Fixed" fill="var(--series-fixed)"/>}</BarChart></ResponsiveContainer></div>
 <div className="scroll" role="region" aria-label="Miner comparison table" tabIndex={0}><table><thead><tr><th>Miner</th><th>Score</th><th>Rank</th><th>Share (%)</th></tr></thead><tbody>{result.baseline.map((b:Metric,i:number)=><tr key={i}><td>M{i+1}</td>{(['score','rank','weight'] as const).map(k=><td key={k}>{b[k]} → {result.observed[i][k]}{fixed&&' → '+fixed.observed[i][k]}</td>)}</tr>)}</tbody></table></div>
 <p>Baseline → observed{fixed?' → mitigated':''}. Shares normalize scores within this assessment only. No emission estimates.</p></article>
}
export function download(run:any,fix:any,replay:any,report=false){
 const {config:c,result:r}=run.data
 const evidence=JSON.stringify({simulation:!run.data.result.evidence,run,fix:fix||null,replay:replay||null},null,2)
 const body=report?['TaoForge | Assessment #'+run.id,run.created,c.subnet+' / '+c.version,
 'Summary — '+r.finding+' ('+r.severity+'). Policy excess '+r.delta+'.',r.impact,
 'Reproduction — In ForgeLab choose the adapter above, '+c.scenario+' and quality '+c.quality+'. Run baseline and assessment.',
 'Method — Hold quality fixed and replace the first observation with a fixture. Rank descending with lower miner IDs first on ties. Normalize scores by their sum. No emission estimate.',
 'Recommendation — '+r.recommendation,'Verification — '+(fix?.verified?'Passed on this fixture':'Unverified'),'Evidence and impact by miner (array order M1–M8)',evidence].join('\n\n'):evidence
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([body],{type:report?'text/plain':'application/json'}));a.download='taoforge-'+run.id+(report?'.txt':'.json');a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
export function Finding({run,fix}:{run:any,fix:any}){
 const {config:c,result:r}=run.data
 return <article><h3>{r.finding} · {r.severity}</h3><p>{r.description} {r.impact}</p><p>{r.component} · Expected {r.expected}, observed {r.actual} ({r.delta>0?'+':''}{r.delta}).</p><p>{r.recommendation}</p>
 <p>Reproduce in ForgeLab with {c.subnet}, {c.version}, {c.scenario} and quality {c.quality}.</p>
 <strong>{fix?.verified?'Verified on this fixture · '+fix.note:r.delta>0?'Unverified':'No fix required'}</strong>
 <details><summary>Execution log</summary>{r.logs.map((line:string)=><p key={line}>{line}</p>)}</details></article>
}
