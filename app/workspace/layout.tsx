import Workspace from '../Workspace'
import type {Metadata} from 'next'
export const metadata:Metadata={robots:{index:false,follow:false}}

export default function WorkspaceLayout({children}:{children:React.ReactNode}){
 return <><Workspace start="demo"/>{children}</>
}
