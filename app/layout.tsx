import '@fontsource-variable/inter/index.css'
import './style.css'
export const metadata={title:'TaoForge — Economic Security for Bittensor',description:'Compare miner scores, replay simulations and verify mitigations.'}
export default function Layout({children}:{children:React.ReactNode}){
 return <html lang="en" data-scroll-behavior="smooth" suppressHydrationWarning><head><script dangerouslySetInnerHTML={{__html:"try{document.documentElement.dataset.mode=localStorage.mode||'light'}catch{}"}}/></head><body>{children}</body></html>
}

