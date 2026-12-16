const {chromium}=require('playwright-core'),{pathToFileURL}=require('url');
(async()=>{
const b=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']});
try{
const p=await b.newPage({offline:true,viewport:{width:1366,height:768}});
p.on('pageerror',e=>console.log('ERROR',e.stack.slice(0,550)))
await p.goto(pathToFileURL(process.env.V+'/Perde-Sunum-v7.html').href)
p.setDefaultTimeout(6000)
console.log(await p.evaluate(()=>[current,sections.length,document.body.className,!!studio]))
await p.addStyleTag({content:'*{transition-duration:0s!important}'})
for(const [width,height] of [[1366,768],[1024,768],[1920,1080]]){
await p.setViewportSize({width,height})
for(let i=0;i<27;i++){
const id=await p.evaluate(i=>{go(i);return sections[i].id},i)
if(width===1366){
await p.waitForTimeout(450)
await p.evaluate(()=>{for(const a of document.getAnimations())if(a.effect.getTiming().iterations!==Infinity)a.finish()})
if(await p.evaluate(id=>reels.some(r=>r.key===id),id))await p.waitForSelector('.active.rolling video')
await p.screenshot({path:process.env.R+'/shot'+String(i).padStart(2,'0')+'.jpg',quality:77})
if(id==='degisim'){await p.keyboard.press('ArrowRight');console.log(await p.locator('#compare').innerText())}
}
const res=await p.evaluate(()=>{const s=sections[current],a=s.querySelector('.inside').getBoundingClientRect(),f=document.querySelector('footer').getBoundingClientRect();return [s.scrollHeight-s.clientHeight,Math.round(a.top),Math.round(f.top-a.bottom),s.scrollWidth-s.clientWidth]})
if(res[0]>1||res[1]<38||res[2]<-1||res[3]>1)console.log(width,id,res)
}
}
}finally{await b.close()}
})()
