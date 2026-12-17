'use client'
import {useEffect,useState} from 'react'
import {useRouter} from 'next/navigation'
import {Menu,X,ArrowRight,Plus} from 'lucide-react'
import {Button,Brand,Theme} from './ui'
import TrackingForge from './TrackingForge'
import Story from './Story'
import {ForgeFinale} from './PixelScenes'
import Preview from './Preview'
import Workspace from './Workspace'
import {workspacePath} from './workspace-sections'
import {clearWalletConnection} from './WalletConnect'
const links=[['Subnet Explorer','/subnets'],['Product','#product'],['Solutions','#solutions'],['Documentation','#docs'],['Research','#research'],['Free','#free'],['GitHub','https://github.com/opentensor/bittensor']]
const faq=[['Does TaoForge connect to mainnet?','Subnet Explorer reads public Finney metadata. ForgeLab runs local simulations. TaoForge never submits transactions or queries live miners.'],['Can I register my validator?','You can name a subnet and register a versioned local scoring model. Custom code execution is disabled.'],['How are weights calculated?','Each score is divided by the total of all eight scores in that run. These illustrative shares exclude consensus and do not predict emissions.'],['What does a verified fix mean?','The measured excess score disappeared on the selected fixture. Other inputs and production behavior still require independent review.']]
export default function Home(){
 const [view,set]=useState(''),[menu,toggle]=useState(false)
 useEffect(()=>{const sync=()=>set(new URLSearchParams(location.search).get('workspace')||'');sync();window.onpopstate=sync;return ()=>{window.onpopstate=null}},[])
 useEffect(()=>{if(!new URLSearchParams(location.search).get('workspace')){sessionStorage.removeItem('taotoken');sessionStorage.removeItem('taoWorkspace');clearWalletConnection()}},[])
 const router=useRouter()
 function open(name='wallet'){history.pushState({},'','/?workspace='+name);set(name);window.scrollTo({top:0,behavior:'instant'})}
 if(view)return <Workspace start={view}/>
 const nav=links.map(([n,url])=><a key={n} href={url} title={n==='GitHub'?'Bittensor SDK on GitHub':n} onClick={()=>toggle(false)}>{n}</a>)
 return <><header><Brand/><nav>{nav}</nav><Theme/><Button variant="ink" onClick={()=>open('wallet')}>Connect wallet</Button><button aria-label="Menu" aria-expanded={menu} className="mobile" onClick={()=>toggle(!menu)}>{menu?<X/>:<Menu/>}</button>{menu&&<div className="dropdown">{nav}<button className="compact-join" onClick={()=>open('wallet')}>Connect wallet</button></div>}</header>
 <main><div className="hero"><a className="badge" href="#research"><b>τ</b> Economic Security for Bittensor <ArrowRight size={14}/></a>
 <h1>Your Incentive Mechanism<br/>Has <span><TrackingForge/></span> Attackers.</h1>
 <p>TaoForge helps Bittensor subnet developers stress-test incentive mechanisms against adversarial miner strategies, uncover scoring weaknesses and verify mitigations.</p>
 <div className="actions"><Button onClick={()=>open()}>Start Testing <ArrowRight size={18}/></Button><a className="btn soft" href="#product">Explore Platform</a></div><small className="free-note">Connect a wallet to run reproducible ForgeLab tests</small></div>
 <Preview open={section=>section===undefined?open():router.push(workspacePath(section))}/>
 <Story open={()=>open()}/>
 <div className="lower"> <section id="faq"><h2>Questions</h2>{faq.map(([q,a])=><details key={q}><summary>{q}<Plus/></summary><p>{a}</p></details>)}</section>
 </div><ForgeFinale open={()=>open()}/><div className="lower">
 <footer><Brand/><div><strong>Product</strong><a href="#product">Interactive preview</a><a href="#solutions">Tools</a><a href="#free">Free access</a></div><div><strong>Learn</strong><a href="#research">Incentive security</a><a href="#docs">Getting started</a><a href="#faq">Questions</a></div><div><strong>Workspace</strong><button onClick={()=>open()}>Open ForgeLab</button><button onClick={()=>open('wallet')}>Connect wallet</button></div></footer></div></main></>
}

