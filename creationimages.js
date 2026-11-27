'use strict';
// Optional, transactional visual enrichment of a newly prepared deck.
(()=>{
const by=id=>document.getElementById(id), local=()=>location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname);
const MAX=4, BUDGET=2_000_000;
let active=null;
window.creationImagesBusy=false;
const status=t=>by('creationImageStatus').textContent=t;
function signature(){return JSON.stringify([project,...['topic','material','count','genTheme','genArt','genGradient','genmode','aimodel','audience','creationImages'].map(id=>by(id).value),by('autoFinish').checked,by('genProof').checked,by('genIcons').checked]);}
function eligible(s){return ['body','image'].includes(s.layout)&&!s.image&&!s.theme&&!s.elements?.length&&s.heading.trim()&&s.body.trim()&&s.body.length<=260&&lines(s.body).length<=5;}
function fits(s,theme,i){const host=E('div','designMeasure'),art=renderSlide({...s,theme:s.theme||theme},i);host.append(art);document.body.append(host);try{const c=art.querySelector('.imagecaption'),h=art.querySelector('h1'),f=art.querySelector('.foot');return !!c&&c.scrollHeight<=c.clientHeight+3&&c.scrollWidth<=c.clientWidth+3&&h.getBoundingClientRect().bottom<f.getBoundingClientRect().top;}finally{host.remove();}}
async function api(path,body){const r=await fetch(path,{cache:'no-store',signal:AbortSignal.timeout(body?570000:6000),...(body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})});const d=await r.json();if(!r.ok)throw Error(d.error||'Ошибка локального сервера');return d;}
function cancel(){if(active){active.cancel=true;active.stop=true;active.resolve?.(null);}}
by('cancelgen').addEventListener('click',cancel);by('generate').addEventListener('click',cancel);document.addEventListener('keydown',e=>{if(e.key==='Escape'&&active)cancel()});
by('creationImageStop').onclick=()=>{if(active){active.stop=true;by('creationImageStop').disabled=true;status('Остановка после текущего изображения…')}};
window.reviewCreationImages=async (original,generatedIndices=[])=>{
 if(active)return null;
 const deck=validate(original),mode=by('creationImages').value,frozen=signature(),session={stop:false,cancel:false,resolve:null},rows=[],errors=[];active=session;window.creationImagesBusy=true;
 const current=()=>!session.cancel&&!by('gen').hidden&&signature()===frozen;
 const panel=by('creationImageReview'),list=by('creationImageList'),accept=by('creationImageAccept'),skip=by('creationImageSkip'),stopButton=by('creationImageStop');
 const disabled=new Map();for(const id of ['make','makeai','doccreate','creationImages']){const el=by(id);disabled.set(el,el.disabled);el.disabled=true;}
 panel.hidden=false;list.replaceChildren();accept.disabled=skip.disabled=true;stopButton.disabled=false;status('Подбор иллюстраций для нового черновика…');panel.scrollIntoView({block:'nearest'});
 let chars=0,assets=[],ready=false,attempts=0;
 try{
  if(mode==='library'||mode==='both'){try{assets=await window.creationLibraryAssets();}catch(e){errors.push('Локальная библиотека недоступна: '+(e.message||'ошибка хранения'));}}
  if(!current())return null;
  if(mode==='model'||mode==='both'){if(local()){try{ready=!!(await api('/api/image/status')).ready;if(!ready)errors.push('Графическая модель не настроена.');}catch(e){errors.push('Графическая модель недоступна: '+e.message);}}else errors.push('Для графической модели требуется локальный сервер.');}
  const used=new Set();
  const generated=new Set(generatedIndices);
  for(const [i,originalSlide] of deck.slides.entries()){
   const s=generated.has(i)&&originalSlide.layout==='free'?{...originalSlide,layout:'body',elements:[]}:originalSlide;
   if(!current()||session.stop||rows.length>=MAX||chars>=BUDGET)break;
   if(!eligible(s))continue;
   let next=null,caption='';
   if(assets.length){const ranked=assets.filter(a=>!used.has(a.id)&&validImage(a.data)&&chars+a.data.length<=BUDGET).map(a=>({a,n:window.creationLibraryScore(s.heading+' '+s.body,a)})).filter(x=>x.n>=2).sort((a,b)=>b.n-a.n||a.a.name.localeCompare(b.a.name,'ru'));
    for(const {a} of ranked){const candidate={...s,layout:'image',image:a.data,imageAlt:clean(a.name+(a.credit?' · '+a.credit:''),200)};if(fits(candidate,deck.theme,i)){next=candidate;used.add(a.id);caption=a.credit||'Локальная библиотека · источник не указан';break;}}}
   if(!next&&ready&&attempts<MAX){attempts++;status(`Слайд ${i+1}: локальная генерация (${attempts} из ${MAX})…`);try{
    const out=await api('/api/image/generate',{prompt:clean(`${s.heading}. ${s.body}\nКонцептуальная иллюстрация, без надписей, без чисел и логотипов.`,800),shape:'landscape',steps:20,seed:null});
    if(!current())return null;
    if(!validImage(out.image)||!Number.isInteger(out.width)||!Number.isInteger(out.height)||out.width<1||out.height<1||!Number.isInteger(out.seed)||out.seed<0||out.seed>=2**32)throw Error('Некорректное изображение');
    const candidate={...s,layout:'image',image:out.image,imageAlt:'Синтетическая иллюстрация · локальная модель · seed '+out.seed};if(chars+out.image.length>BUDGET||!fits(candidate,deck.theme,i))throw Error('Изображение или текст не помещаются');next=candidate;caption=candidate.imageAlt;
   }catch(e){errors.push(`Слайд ${i+1}: ${e.message||'ошибка генерации'}`);}}
   if(!next)continue;
   chars+=next.image.length;const card=E('section','designPreviewCard'),label=E('label'),check=E('input');check.type='checkbox';check.checked=true;label.append(check,document.createTextNode(` Слайд ${i+1}: ${s.heading}`));card.append(label,renderSlide({...next,theme:deck.theme},i),E('p','muted',caption));list.append(card);rows.push({i,next,check});
  }
  if(!current())return null;
  stopButton.disabled=true;accept.disabled=!rows.length;skip.disabled=false;status([`Предложено иллюстраций: ${rows.length}. ${session.stop?'Очередь остановлена. ':''}Проверьте изображения; исходный проект ещё не изменён.`,...errors].join('\n'));
  return await new Promise(resolve=>{session.resolve=resolve;const finish=use=>{if(!current()){by('genmsg').textContent='Настройки или проект изменились. Повторите создание.';resolve(null);return;}const selected=use?rows.filter(r=>r.check.checked):[];const result=validate({...deck,slides:deck.slides.map((s,i)=>selected.find(r=>r.i===i)?.next||s)});resolve({deck:result,report:`Иллюстрации: добавлено ${selected.length}, замечаний ${errors.length}. Синтетические изображения не подтверждают факты.`});};accept.onclick=()=>finish(true);skip.onclick=()=>finish(false);});
 }finally{active=null;window.creationImagesBusy=false;for(const [el,value] of disabled)el.disabled=value;panel.hidden=true;list.replaceChildren();accept.onclick=skip.onclick=null;accept.disabled=skip.disabled=stopButton.disabled=true;}
};
})();
