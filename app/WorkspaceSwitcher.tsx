'use client'
import {useEffect,useState} from 'react'
import {Button} from './ui'

type Workspace={id:string,name:string,role:string}
type Request=(path:string,body?:object)=>Promise<any>

function Members({request,id}:{request:Request,id:string}){
 const [members,setMembers]=useState<{account:string,role:string}[]>([]),[error,fail]=useState('')
 const refresh=async()=>setMembers(await request('workspaces/'+id+'/members'))
 useEffect(()=>{refresh().catch(e=>fail(e.message))},[id])
 async function revoke(name:string){
  if(!window.confirm('Revoke workspace access for '+name+'?'))return
  try{await request('workspaces/'+id+'/members/revoke',{name});await refresh()}catch(e){fail((e as Error).message)}
 }
 return <><h4>Members</h4>{members.map(m=><p key={m.account}>{m.account} · {m.role} {m.role!=='owner'&&
 <button onClick={()=>revoke(m.account)}>Revoke</button>}</p>)}{error&&<p role="alert">{error}</p>}</>
}

export default function WorkspaceSwitcher({request}:{request:Request}){
 const [spaces,setSpaces]=useState<Workspace[]>([]),[error,fail]=useState(''),[busy,wait]=useState(false)
 const [memberRevision,setMemberRevision]=useState(0)
 const refresh=async()=>setSpaces(await request('workspaces'))
 useEffect(()=>{refresh().catch(e=>fail(e.message))},[])
 function switchTo(id:string){
  if(id)sessionStorage.taoWorkspace=id
  else sessionStorage.removeItem('taoWorkspace')
  location.reload()
 }
 async function submit(path:string,body:object){
  wait(true);fail('')
  try{const result=await request(path,body);await refresh();return result}
  catch(e){fail((e as Error).message)}
  finally{wait(false)}
 }
 return <details className="profile"><summary>Workspace ▾</summary><div className="dropdown">
 <label>Active workspace<select value={typeof window==='undefined'?'':sessionStorage.taoWorkspace||''} onChange={e=>switchTo(e.target.value)}>
 {spaces.map(s=><option key={s.id} value={s.id}>{s.name} · {s.role}</option>)}</select></label>
 <form onSubmit={async e=>{e.preventDefault();const data=Object.fromEntries(new FormData(e.currentTarget));const result=await submit('workspaces',data);if(result)switchTo(result.id)}}>
 <label>New workspace<input name="name" required maxLength={80}/></label><Button disabled={busy}>Create workspace</Button></form>
 {spaces.some(s=>s.id===sessionStorage.getItem('taoWorkspace')&&s.role==='owner')&&
 <form onSubmit={async e=>{e.preventDefault();const data=Object.fromEntries(new FormData(e.currentTarget));const result=await submit('workspaces/'+sessionStorage.taoWorkspace+'/members',data);if(result)setMemberRevision(n=>n+1)}}>
 <label>Account username or wallet address<input name="name" required minLength={3} maxLength={60}/></label>
 <label>Role<select name="role"><option value="viewer">Viewer</option><option value="editor">Editor</option></select></label>
 <Button disabled={busy}>Add member</Button></form>}
 {spaces.some(s=>s.id===sessionStorage.getItem('taoWorkspace')&&s.role==='owner')&&
 <Members key={memberRevision} request={request} id={sessionStorage.taoWorkspace}/>}
 {error&&<p role="alert">{error}</p>}</div></details>
}
