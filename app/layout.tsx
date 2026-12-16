import '@fontsource-variable/inter/index.css'
import './style.css'
import type {Metadata,Viewport} from 'next'
export const metadata:Metadata={
 title:{default:'TaoForge — Economic Security for Bittensor',template:'%s · TaoForge'},
 description:'Stress-test Bittensor incentive mechanisms, uncover scoring weaknesses, replay attacks, and verify mitigations with reproducible evidence.',
 applicationName:'TaoForge',
 keywords:['Bittensor','TAO','subnet security','validator scoring','adversarial testing','ForgeLab'],
 authors:[{name:'TaoForge'}],creator:'TaoForge',publisher:'TaoForge',
 metadataBase:new URL('https://tao-forge-alpha.vercel.app'),
 alternates:{canonical:'/'},
 openGraph:{type:'website',siteName:'TaoForge',title:'TaoForge — Economic Security for Bittensor',description:'Stress-test incentive mechanisms and verify mitigations with reproducible evidence.',url:'/',images:[{url:'/icon.svg',width:512,height:512,alt:'TaoForge'}]},
 twitter:{card:'summary',title:'TaoForge — Economic Security for Bittensor',description:'Adversarial testing infrastructure for Bittensor subnet developers.',images:['/icon.svg']},
 icons:{icon:'/icon.svg',shortcut:'/icon.svg'},robots:{index:true,follow:true}
}
export const viewport:Viewport={width:'device-width',initialScale:1,viewportFit:'cover',themeColor:'#ffffff'}
export default function Layout({children}:{children:React.ReactNode}){
 return <html lang="en" data-scroll-behavior="smooth" suppressHydrationWarning><head><script dangerouslySetInnerHTML={{__html:"try{document.documentElement.dataset.mode=localStorage.mode||'light'}catch{}"}}/></head><body>{children}</body></html>
}

