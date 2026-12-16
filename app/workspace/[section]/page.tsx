import {notFound} from 'next/navigation'
import {sections} from '../../workspace-sections'

export function generateStaticParams(){
 return sections.map(([section])=>({section}))
}

export default async function WorkspacePage({params}:{params:Promise<{section:string}>}){
 const {section}=await params
 if(!sections.some(([slug])=>slug===section))notFound()
 return null
}
