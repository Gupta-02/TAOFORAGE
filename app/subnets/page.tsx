'use client'

import SubnetCatalog from '../SubnetCatalog'
import ChainBalance from '../ChainBalance'
import {Brand} from '../ui'
import {TaostatsNetwork} from '../TaostatsIntegration'

async function publicRequest(path:string){
 const response=await fetch('/api/v1/'+path)
 const data=await response.json().catch(()=>null)
 if(!response.ok)throw Error(typeof data?.detail==='string'?data.detail:'Subnet data unavailable.')
 return data
}

export default function PublicSubnets(){
 return <main className="lower">
  <div className="row"><Brand/><a className="btn soft" href="/?workspace=wallet">Connect wallet</a></div>
  <h1>Subnet Explorer</h1>
  <p>Browse public Bittensor chain data. Connect a wallet to use a persistent workspace.</p>
  <SubnetCatalog request={publicRequest} publicView/>
  <ChainBalance request={publicRequest}/>
  <TaostatsNetwork request={publicRequest}/>
 </main>
}
