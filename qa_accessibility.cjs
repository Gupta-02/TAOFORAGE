const {chromium} = require('playwright')
const axe=require('axe-core')
const origin=process.env.TAOFORGE_BROWSER_URL||'http://127.0.0.1:13001'
async function main(){
 const browser=await chromium.launch({channel:'chrome'})
 try{
  for(const width of [390,768,1280,1440]){
   const page=await browser.newPage({viewport:{width,height:850}})
   for(const route of ['/', '/subnets','/workspace/forgelab']){
    await page.goto(origin+route,{waitUntil:'domcontentloaded'})
    await page.waitForTimeout(700)
    const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
    if(overflow>1)throw Error(route+' has '+overflow+'px overflow at '+width)
    if(width===390||width===1440){
     await page.addScriptTag({content:axe.source})
     const result=await page.evaluate(()=>axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}}))
     const serious=result.violations.filter(v=>v.impact==='critical'||v.impact==='serious')
     if(serious.length)throw Error(route+' '+width+' accessibility '+JSON.stringify(serious.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}))))
    }
    console.log('PASS',route,width,'no overflow or serious accessibility violations')
   }
   await page.close()
  }
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
