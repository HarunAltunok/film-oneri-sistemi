const $=s=>document.querySelector(s), hero=$('.hero video'), dialog=$('dialog'), load=$('#load')
if(matchMedia('(prefers-reduced-motion: reduce)').matches){hero.autoplay=false;hero.pause()}
function toggle(){ $('#pause').textContent=hero.paused?'▶  Oynat':'Ⅱ  Durdur' }
hero.onplay=hero.onpause=toggle;toggle()
$('#pause').onclick=()=>hero.paused?hero.play():hero.pause()
const metrics=['İlk onda en az bir saklı beğeni bulunan denemelerin oranı.','İsabetler listenin başına yaklaştıkça puan artar.','Saklı beğenilerin ilk onda bulunan kısmının ortalaması.']
const rows=[['Önceki Perde',53.37,.147,14.82],['SASRec',54.75,.1507,15.76],['HSTU',55.49,.153,16.11],['Perde · KNN + SASRec',57.45,.1612,16.65],['KNN + SASRec + HSTU',58.63,.1638,17.36]]
const tabs=[...document.querySelectorAll('.tabs button')]
tabs.forEach((b,i)=>b.onclick=()=>{
 tabs.forEach(t=>t.setAttribute('aria-pressed',t===b))
 $('#bars').innerHTML=rows.map((r,k)=>'<div class="bar '+(k===3?'best':'')+'"><b>'+(i===1?'':'%')+r[i+1].toFixed(i===1?4:2).replace('.',',')+'</b>'+r[0]+'<i style="width:'+r[i+1]*100/[65,.18,20][i]+'%"></i></div>').join('')
 $('#meaning').textContent=metrics[i]
})
tabs[0].click()
let url,request,resume,token=0
async function bundle(){
 const data=[]
 for(let i=0;i<CHUNK_COUNT;i++){
 load.innerHTML='Sunum ve model yükleniyor<progress max="CHUNK_COUNT" value="'+i+'"></progress>'+Math.round(i*100/CHUNK_COUNT)+'% · 98 MB'
 const res=await fetch('perde'+i+'.bin')
 if(!res.ok)throw Error()
 data.push(await res.blob())
 }
 load.textContent='Model hazırlanıyor…'
 const stream=new Blob(data).stream().pipeThrough(new DecompressionStream('gzip'))
 return URL.createObjectURL(new Blob([await new Response(stream).blob()],{type:'text/html;charset=utf-8'}))
}
dialog.onclose=()=>{token++;dialog.querySelector('iframe,video')?.remove();if(resume)hero.play().catch(()=>{})}
$('#close').onclick=()=>dialog.close()
async function openShow(mode){
 const id=++token
 resume=!hero.paused;hero.pause();load.hidden=true;dialog.showModal()
 if(mode==='film'){
 const v=document.createElement('video');v.src='ozet.mp4';v.playsInline=true;v.controls=true;v.autoplay=true;dialog.append(v);return
 }
 load.hidden=false
 try{
 url=await(request??=bundle())
 if(id!==token)return
 if(mode==='indir'){const link=document.createElement('a');link.href=url;link.download='Perde-V7.html';link.click();dialog.close();return}
 const frame=document.createElement('iframe');frame.title='Perde';frame.allowFullscreen=true
 frame.src=url+'#'+mode
 frame.onload=()=>{load.hidden=true;frame.contentWindow.focus()}
 dialog.append(frame)
 }catch(e){request=null;load.textContent='Dosya yüklenemedi. Bağlantınızı kontrol edip güncel Chrome ile tekrar deneyin.'}
}
document.querySelectorAll('[data-show]').forEach(b=>b.onclick=()=>openShow(b.dataset.show))
$('#save').onclick=()=>openShow('indir')
