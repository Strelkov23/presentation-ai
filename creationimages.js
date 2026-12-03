'use strict';
// Optional, transactional visual enrichment of a newly prepared deck.
(()=>{
const by=id=>document.getElementById(id), local=()=>location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname);
const BUDGET=2_000_000;
const artStyles={
 photo:{label:'Концептуальная фотография',description:'Conceptual editorial photography, natural light, coherent color grading, uncluttered composition.'},
 illustration:{label:'Редакционная иллюстрация',description:'Editorial illustration, clean expressive shapes, consistent refined illustration style, restrained colors.'},
 abstract:{label:'Абстрактная графика',description:'Abstract conceptual artwork, simple sculptural geometric forms, generous negative space.'},
 technical:{label:'Предметная иллюстрация',description:'Clear conceptual technical illustration, simplified objects, neutral background, precise visual hierarchy.'},
 painterly:{label:'Живописная иллюстрация',description:'Painterly editorial illustration, subtle brush textures, unified composition, restrained colors.'}
};
const genreStyles={auto:'illustration',overview:'illustration',learning:'illustration',story:'painterly',creative:'abstract',tutorial:'technical',product:'photo',report:'technical',research:'technical'};
function imageShape(slide,shape='landscape'){
 if(['landscape','square','portrait'].includes(shape))return shape;
 if(shape!=='auto')return 'landscape';
 const length=slide.body.trim().length,rows=slide.body.split('\n').filter(v=>v.trim()).length;
 return length<=100&&rows<=2?'landscape':length>=180||rows>=4?'portrait':'square';
}
function imageArtDirection(slide,theme,style='auto',genre='auto',shape='landscape'){
 const key=style==='auto'?(genreStyles[genre]||'illustration'):Object.hasOwn(artStyles,style)?style:'illustration';
 const chosen=artStyles[key],format=imageShape(slide,shape);
 const geometry={landscape:'Wide balanced scene, one focal subject, visual breathing room.',square:'Centered focal subject, balanced square framing.',portrait:'Vertical composition, one focal subject, uncluttered background.'}[format];
 const prefix=chosen.description+' '+geometry+' Palette inspired by '+theme.bg+', '+theme.ac+'. ';
 const suffix=' Conceptual synthetic illustration, not documentary evidence. No text, numbers, logos or charts.';
 const content=clean('Subject: '+slide.heading+'. Context: '+slide.body.replace(/\s+/gu,' ').trim(),800-prefix.length-suffix.length);
 return {style:key,label:chosen.label,shape:format,prompt:prefix+content+suffix};
}
window.creationImageArtDirection=imageArtDirection;window.creationImageShape=imageShape;
let active=null;
window.creationImagesBusy=false;
const status=t=>by('creationImageStatus').textContent=t;
function signature(){return JSON.stringify([project,...['topic','material','count','genTheme','genArt','genRhythm','genGradient','genmode','aimodel','audience','genGenre','genTask','genTerms','creationImages','creationImageCount','creationImageDistribution','creationImageStyle','creationImageShape','creationImageComposition'].map(id=>by(id).value),by('autoFinish').checked,by('genProof').checked,by('genIcons').checked,window.PresentationTemplateGeometry?.generationToken?.()||[]]);}
function eligible(s){return ['body','image'].includes(s.layout)&&!s.image&&!s.theme&&!s.elements?.length&&s.heading.trim()&&s.body.trim()&&s.body.length<=260&&lines(s.body).length<=5&&!lines(s.body).some(r=>r.includes('|')||r==='---');}
// Select separated positions first; keep all remaining candidates as fallbacks.
function spacedOrder(entries,limit,mode){
 if(mode!=='spread'||entries.length<=limit)return entries.slice();
 const remaining=entries.slice(),chosen=[];
 while(remaining.length){
  let best=0;
  if(!chosen.length&&limit===1){const center=(remaining[0].i+remaining.at(-1).i)/2;for(let j=1;j<remaining.length;j++)if(Math.abs(remaining[j].i-center)<Math.abs(remaining[best].i-center))best=j;}
  if(chosen.length){
   const distance=e=>Math.min(...chosen.map(x=>Math.abs(x.i-e.i)));
   for(let j=1;j<remaining.length;j++)if(distance(remaining[j])>distance(remaining[best]))best=j;
  }
  chosen.push(remaining.splice(best,1)[0]);
 }
 return chosen;
}
window.creationImageOrder=spacedOrder;
// Avoid replacing a diagram, a data table or an explicitly labelled
// comparison with an unrelated photograph, even when automatic design
// could not produce a suitable structured layout.
function illustrationProtected(s){
 const rows=lines(s.body);
 if(rows.some(r=>/[|→]/u.test(r)||/^\s*(?:\d+[.)]|[IVX]+[.)])\s+/iu.test(r)))return true;
 if(window.rhetoricalRole?.(s)||window.explanationPattern?.(s)||window.structuredEditorialPattern?.(s))return true;
 if(['metrics','matrix','timeline','process','structure'].includes(window.classifyAutoVisual?.(s)))return true;
 if(/^(?:\d+(?:\.\d+)*\.?\s+)?(?:выводы|заключение|итоги|резюме|источники|список литературы|библиография|references|bibliography|conclusions?|summary)(?:\s*[:.—–-].*)?$/iu.test(s.heading.trim()))return true;
 const numeric=rows.filter(v=>/^[^:：]{1,45}[:：]\s*[+\-−]?\d[\d\s.,]*(?:%|‰|₽|руб\.?|млн|млрд|тонн[а-я]*|кг|шт\.?|чел\.?)?\s*$/iu.test(v));
 return numeric.length>=2;
}
window.creationIllustrationProtected=illustrationProtected;
function illustrationEligible(s){return eligible(s)&&!illustrationProtected(s)}
// Distribute preferred slots around the interior of the deck. Unlike
// farthest-first placement, this does not favor the first and last pages.
// A confident library match can beat a nearby weaker slot within each band.
function planIllustrationOrder(entries,limit,mode,rank=null){
 if(mode!=='spread'||entries.length<=limit)return entries.slice();
 const n=Math.max(1,Math.min(entries.length,Number.isInteger(limit)?limit:1));
 const sorted=entries.slice().sort((a,b)=>a.i-b.i),used=new Set(),preferred=[];
 const strength=e=>{const value=rank?.(e)?.choice?.match?.n;return Number.isFinite(value)?Math.min(30,Math.max(0,value)):0};
 const scores=new Map(sorted.map(e=>[e.i,strength(e)]));
 for(let k=0;k<n;k++){
  const start=Math.floor(k*sorted.length/n),end=Math.floor((k+1)*sorted.length/n),band=sorted.slice(start,end);
  const target=(band[0].i+band.at(-1).i)/2;
  const cost=e=>Math.abs(e.i-target)*3-(scores.get(e.i)||0)*.35+e.s.body.length/260;
  band.sort((a,b)=>cost(a)-cost(b)||a.i-b.i);
  const best=band[0];preferred.push(best);used.add(best.i);
 }
 const rest=sorted.filter(e=>!used.has(e.i));
 return [...preferred,...rest.sort((a,b)=>(scores.get(b.i)||0)-(scores.get(a.i)||0)||a.i-b.i)];
}
window.creationIllustrationEligible=illustrationEligible;
window.creationIllustrationPlan=planIllustrationOrder;
// Reserve a shared asset for a clearly stronger, confident slide match.
// Equal or ambiguous claims remain available for explicit human selection.
// Scores are lexical metadata signals, not recognition or factual evidence.
function libraryReservations(entries,assets,rank){
 const byAsset=new Map(),initial=new Map(),owners=new Map();
 if(entries.length>40||assets.length>60)return {owners,initial};
 for(const {i,s} of entries){
  const result=rank(s,assets);initial.set(i,result);
  const primary=result?.choice,score=primary?.match?.n;
  if(primary?.a?.id==null||!Number.isFinite(score)||score<=0)continue;
  const list=byAsset.get(primary.a.id)||[];
  list.push({i,score});byAsset.set(primary.a.id,list);
 }
 for(const [id,list] of byAsset){
  list.sort((a,b)=>b.score-a.score||a.i-b.i);
  if(list.length===1||list[0].score-list[1].score>=3)owners.set(id,list[0].i);
 }
 return {owners,initial};
}
window.creationLibraryReservations=libraryReservations;
function fits(s,theme,i){
 const host=E('div','designMeasure'),art=renderSlide({...s,theme:s.theme||theme},i);
 host.append(art);document.body.append(host);
 try{
  const c=art.querySelector('.imagecaption'),h=art.querySelector('h1'),f=art.querySelector('.foot'),g=art.querySelector('.imagegrid');
  if(!c||!h||!f||!g)return false;
  const footer=f.getBoundingClientRect(),header=h.getBoundingClientRect(),grid=g.getBoundingClientRect();
  const textFits=e=>e.scrollHeight<=e.clientHeight+3&&e.scrollWidth<=e.clientWidth+3;
  return [c,h,f,...art.querySelectorAll('.kicker,.foot span')].every(textFits)&&header.bottom<=grid.top+2&&grid.bottom<=footer.top+2;
 }finally{host.remove();}
}
// All alternatives reuse the same embedded bitmap; no extra inference or download.
function editorialImage(s,t,style){
 const elements=[],fg=t.fg,ac=contrast(t.bg,t.ac)>=4.5?t.ac:fg,tint=mix(t.bg,t.ac,.12);
 let ok=true;
 const rect=(x,y,w,h,color)=>elements.push({kind:'rect',x,y,w,h,color});
 const tx=(text,x,y,w,h,font,bold,min=16)=>{if(!text)return;const fitted=exportTextFit(text,w*13.333333/100,h*7.5/100,font,t.font,bold),size=fitted.size;if(!fitted.fits||size<min)ok=false;elements.push({kind:'text',text,x,y,w,h,font:size,bold,color:fg})};
 const photo=(x,y,w,h)=>elements.push({kind:'photo',x,y,w,h,image:s.image,alt:s.imageAlt});
 // Fit the photograph in physical slide units, then convert to editor percentages.
 // Frame the actual image, not the unused area around it; never crop or resample.
 function fittedPhoto(x,y,w,h){
  const f=imageFit(s.image,x*13.333333/100,y*7.5/100,w*13.333333/100,h*7.5/100);
  const px=f.x/13.333333*100,py=f.y/7.5*100,pw=f.w/13.333333*100,ph=f.h/7.5*100;
  if(pw<5||ph<5){ok=false;return}
  rect(px-1,py-1,pw+2,ph+2,ac);photo(px,py,pw,ph);
 }
 if(style==='adaptive-left'||style==='adaptive-right'){
  const left=style==='adaptive-left',px=left?7:53,tx0=left?53:6;
  fittedPhoto(px,17,40,65);
  tx(s.kicker,tx0,5,40,8,14,false,10);
  tx(s.heading,tx0,16,40,25,34,true,22);
  rect(tx0,44,12,1,ac);
  tx(s.body,tx0,49,40,36,26,false);
 }else if(style==='adaptive-wide'){
  tx(s.kicker,6,3,88,7,14,false,10);tx(s.heading,6,11,88,15,34,true,22);
  const short=s.body.trim().length<=100;
  fittedPhoto(8,28,84,short?44:38);
  tx(s.body,6,short?75:70,88,short?13:18,24,false);
 }else if(style==='framed-side'){
  tx(s.kicker,6,3,88,7,14,false,10);tx(s.heading,6,11,88,15,34,true,22);
  rect(6,31,42,55,tint);fittedPhoto(9,34,36,49);rect(53,31,13,1,ac);
  tx(s.body,53,36,41,49,26,false);
 }else if(style==='feature'){
  rect(0,0,45,100,tint);rect(5,14,39,66,ac);photo(7,16,35,62);
  tx(s.kicker,49,5,45,8,14,false,10);tx(s.heading,49,16,45,26,34,true,22);
  rect(49,45,13,1,ac);tx(s.body,49,49,45,36,26,false);
 }else{
  tx(s.kicker,6,3,88,7,14,false,10);tx(s.heading,6,11,88,15,34,true,22);
  rect(6,28,12,1,ac);rect(6,34,88,32,tint);photo(7,35,86,30);
  tx(s.body,6,69,88,18,24,false);
 }
 tx(s.source,6,91,88,7,12,false,10);
 return ok?{...s,layout:'free',image:'',elements:validElements(elements)}:null;
}
// Check the actual embedded photo and every visible text field, not just metadata.
function imageContentPreserved(source,next){
 if(!next||!['heading','body','notes','source','kicker','imageAlt'].every(k=>source[k]===next[k]))return false;
 if(next.layout==='image')return next.image===source.image;
 if(next.layout!=='free'||next.image)return false;
 const elements=next.elements||[],photos=elements.filter(o=>o.kind==='photo'&&!o.hidden&&(o.opacity??100)>0);
 const texts=elements.filter(o=>o.kind==='text'&&!o.hidden&&(o.opacity??100)>0).map(o=>String(o.text).trim().replace(/\s+/gu,' '));
 const expected=['heading','body','kicker','source'].map(k=>String(source[k]||'').trim().replace(/\s+/gu,' ')).filter(Boolean);
 const complete=expected.every(value=>{const index=texts.indexOf(value);if(index<0)return false;texts.splice(index,1);return true});
 return photos.length===1&&photos[0].image===source.image&&(photos[0].alt||'')===(source.imageAlt||'')&&
 complete;
}
window.creationImageContentPreserved=imageContentPreserved;

function alternatives(s,theme,i){
 const t=s.theme||theme,options=[];
 const add=(label,next)=>{if(!imageContentPreserved(s,next))return;
  if(next.layout==='image'&&!fits(next,theme,i))return;
  if(next.layout==='free'&&window.presentationQualityReport({theme:t,slides:[next]}).flagged)return;
  if(!options.some(o=>JSON.stringify(o.slide)===JSON.stringify(next)))options.push({label,slide:next});
 };
 add('Исходная композиция',s);
 add(s.imageSide==='right'?'Изображение слева':'Изображение справа',{...s,imageSide:s.imageSide==='right'?'left':'right'});
 add('Редакционная · крупная иллюстрация',editorialImage(s,t,'feature'));
 add('Редакционная · рамка и текст',editorialImage(s,t,'framed-side'));
 add('Панорама · текст под изображением',editorialImage(s,t,'panorama'));
 add('По пропорциям · фото слева',editorialImage(s,t,'adaptive-left'));
 add('По пропорциям · фото справа',editorialImage(s,t,'adaptive-right'));
 add('По пропорциям · фото над текстом',editorialImage(s,t,'adaptive-wide'));
 return options;
}
window.creationImageAlternatives=alternatives;
// Prefer actual readable native text and usable picture area over a
// fixed label order. Keep the existing aspect-based preference as a tie-break.
function recommendImageLayout(s,options,i){
 if(!options.length)return -1;
 const fit=imageFit(s.image,0,0,1,1),ratio=fit.w/fit.h;
 const side=i%2?'справа':'слева',other=i%2?'слева':'справа';
 const sideLabels=['По пропорциям · фото '+side,'По пропорциям · фото '+other];
 const labels=ratio>=1.35&&s.body.length<=100?['По пропорциям · фото над текстом',...sideLabels]:ratio<.85?sideLabels:([...sideLabels,'Редакционная · рамка и текст']);
 const fallback=labels.map(label=>options.findIndex(o=>o.label===label)).find(j=>j>=0)??0;
 const candidates=[];
 for(const [index,o] of options.entries()){
  const slide=o.slide;if(slide?.layout!=='free')continue;
  const elements=slide.elements||[],photo=elements.find(e=>e.kind==='photo'&&!e.hidden);
  const title=elements.find(e=>e.kind==='text'&&e.text===s.heading&&!e.hidden);
  const body=elements.find(e=>e.kind==='text'&&e.text===s.body&&!e.hidden);
  // Caption-free image slides are valid too; do not make a nonexistent
  // body text box a prerequisite for native layout selection.
  const bodyFont=body?.font??(s.body.trim()?NaN:24);
  if(!photo||!title||![photo.w,photo.h,title.font,bodyFont].every(Number.isFinite)||photo.w<=0||photo.h<=0)continue;
  const fitted=imageFit(s.image,0,0,photo.w*13.333333/100,photo.h*7.5/100);
  const area=fitted.w*fitted.h,frame=photo.w*photo.h/100;
  const coverage=frame>0?Math.min(1,area/frame):0;
  if(!Number.isFinite(area)||area<=0)continue;
  const preference=labels.indexOf(o.label);
  const score=Math.min(32,bodyFont)*2+Math.min(42,title.font)*.8+Math.min(45,area)*.65+coverage*3+(preference===0?4:preference===1?1:0);
  candidates.push({index,score});
 }
 if(!candidates.length){const original=options.findIndex(o=>o.slide?.layout==='image');return original>=0?original:fallback;}
 return candidates.sort((a,b)=>b.score-a.score||Number(b.index===fallback)-Number(a.index===fallback)||a.index-b.index)[0].index;
}
window.recommendCreationImageLayout=recommendImageLayout;
async function api(path,body){const r=await fetch(path,{cache:'no-store',signal:AbortSignal.timeout(body?570000:6000),...(body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})});const d=await r.json();if(!r.ok)throw Error(d.error||'Ошибка локального сервера');return d;}
// Embedded bitmaps may have multiple library IDs or Commons file names.
// Compare complete encoded image values, never partial hashes or names.
// Exact duplicates only: resized or visually similar files may differ.
function embeddedImages(s){
 const result=[];
 if(validImage(s?.image))result.push(s.image);
 for(const o of s?.elements||[])if(o.kind==='photo'&&validImage(o.image))result.push(o.image);
 return [...new Set(result)];
}
function existingImageIndex(deck){
 const images=new Map();
 for(const [i,s] of deck.slides.entries())for(const data of embeddedImages(s)){
  if(!images.has(data))images.set(data,i);
 }
 return images;
}
function selectedImageConflicts(rows,existing=new Map()){
 const ids=new Map(),images=new Map(existing),pairs=new Map();
 const pair=(a,b)=>{if(a!==b){const p=[Math.min(a,b)+1,Math.max(a,b)+1];pairs.set(p.join(':'),p)}};
 for(const row of rows.filter(r=>r.check.checked).sort((a,b)=>a.i-b.i)){
  if(row.assetId!=null){
   if(ids.has(row.assetId))pair(ids.get(row.assetId),row.i);
   else ids.set(row.assetId,row.i);
  }
  for(const image of embeddedImages(row.next)){
   if(images.has(image))pair(images.get(image),row.i);
   else images.set(image,row.i);
  }
 }
 return [...pairs.values()];
}
window.creationImageConflicts=selectedImageConflicts;
window.creationExistingImageIndex=existingImageIndex;
function cancel(){if(active){active.cancel=true;active.stop=true;active.resolve?.(null);}}
by('cancelgen').addEventListener('click',cancel);by('generate').addEventListener('click',cancel);document.addEventListener('keydown',e=>{if(e.key==='Escape'&&active)cancel()});
by('creationImageStop').onclick=()=>{if(active){active.stop=true;by('creationImageStop').disabled=true;status('Остановка после текущего изображения…')}};
window.reviewCreationImages=async (original,generatedIndices=[])=>{
 if(active)return null;
 const deck=validate(original),mode=by('creationImages').value,limit=Number(by('creationImageCount').value)||4,distribution=by('creationImageDistribution').value,frozen=signature(),session={stop:false,cancel:false,resolve:null},rows=[],errors=[];active=session;window.creationImagesBusy=true;
 const current=()=>!session.cancel&&!by('gen').hidden&&signature()===frozen;
 const panel=by('creationImageReview'),list=by('creationImageList'),accept=by('creationImageAccept'),skip=by('creationImageSkip'),stopButton=by('creationImageStop');
 const disabled=new Map();for(const id of ['make','makeai','doccreate','creationImages','creationImageCount','creationImageDistribution','creationImageStyle','creationImageShape','creationImageComposition']){const el=by(id);disabled.set(el,el.disabled);el.disabled=true;}
 panel.hidden=false;list.replaceChildren();accept.disabled=skip.disabled=true;stopButton.disabled=false;status('Подбор иллюстраций для нового черновика…');panel.scrollIntoView({block:'nearest'});
 const existing=existingImageIndex(deck);
 let chars=0,assets=[],ready=false,attempts=0,onlineSearches=0,onlineDownloads=0,reviewReady=false,reviewStatus='';
 const updateSelection=()=>{
  if(!reviewReady)return;
  const conflicts=selectedImageConflicts(rows,existing);
  accept.disabled=!rows.length||conflicts.length>0;
  status(reviewStatus+(conflicts.length?'\nОдна фотография выбрана для нескольких слайдов: '+conflicts.map(pair=>pair.join(' и ')).join('; ')+'. Выберите другие изображения или снимите отметку.':''));
 };
 try{
  if(mode==='library'||mode==='both'){try{assets=await window.creationLibraryAssets();}catch(e){errors.push('Локальная библиотека недоступна: '+(e.message||'ошибка хранения'));}}
  if(!current())return null;
  if(mode==='model'||mode==='both'){if(local()){try{ready=!!(await api('/api/image/status')).ready;if(!ready)errors.push('Графическая модель не настроена.');}catch(e){errors.push('Графическая модель недоступна: '+e.message);}}else errors.push('Для графической модели требуется локальный сервер.');}
  const used=new Set(),usedBitmaps=new Set(existing.keys());
  const onlineCache=new Map();
  const style=by('creationImageStyle').value,shape=by('creationImageShape').value,genre=by('genGenre').value,composition=by('creationImageComposition').value;
  const generated=new Set(generatedIndices);
  const entries=deck.slides.map((originalSlide,i)=>({i,s:generated.has(i)&&originalSlide.layout==='free'?{...originalSlide,layout:'body',elements:[]}:originalSlide})).filter(e=>illustrationEligible(e.s));
  const planningAssets=assets.filter(a=>validImage(a.data)&&!usedBitmaps.has(a.data)&&a.data.length<=BUDGET);
  const order=planIllustrationOrder(entries,limit,distribution,planningAssets.length?e=>window.creationLibraryRank(e.s,planningAssets):null);
  // Only reserve within the preferred positions; fallback slides must not
  // consume the budget of the requested illustration distribution.
  const plan=libraryReservations(order.slice(0,limit),planningAssets,window.creationLibraryRank);
  for(const {i,s} of order){
   if(!current()||session.stop||rows.length>=limit||chars>=BUDGET)break;
   let next=null,caption='',imageChoices=[],nextOptions=[],assetId=null;
   if(assets.length){
    const available=assets.filter(a=>!used.has(a.id)&&validImage(a.data)&&!usedBitmaps.has(a.data)&&chars+a.data.length<=BUDGET);
    const reserved=available.filter(a=>plan.owners.has(a.id)&&plan.owners.get(a.id)!==i);
    const remaining=available.filter(a=>!plan.owners.has(a.id)||plan.owners.get(a.id)===i);
    const prior=plan.initial.get(i);
    const ranked=window.creationLibraryRank(s,remaining);
    // If reserving an image changes the original preferred match, offer the
    // alternatives for review instead of silently lowering the relevance bar.
    const changedByReservation=reserved.length>0&&!!ranked.choice&&!!prior&&
     (!prior.choice||prior.choice.a?.id!==ranked.choice.a?.id);
    for(const [id,owner] of plan.owners)if(owner===i)plan.owners.delete(id);
    const makeCandidate=item=>{const a=item?.a;if(!a||used.has(a.id)||!validImage(a.data)||usedBitmaps.has(a.data)||chars+a.data.length>BUDGET)return null;
     const candidate={...s,layout:'image',image:a.data,imageAlt:clean(a.name+(a.credit?' · '+a.credit:''),200)};
     const options=alternatives(candidate,deck.theme,i);if(!options.length)return null;
     return {id:a.id,label:a.name,slide:candidate,options,caption:(a.credit||'Локальная библиотека · источник не указан')+' · Совпадения в метаданных: '+(item.match?.words||[]).join(', ')+'.'};
    };
    const primary=changedByReservation?null:makeCandidate(ranked.choice);
    if(primary){next=primary.slide;nextOptions=primary.options;assetId=primary.id;used.add(primary.id);usedBitmaps.add(primary.slide.image);caption=primary.caption}
    else{
     const pool=changedByReservation?[ranked.choice,...(ranked.alternatives||[])]:ranked.choice?ranked.alternatives:ranked.candidates;
     const seenImages=new Set();
     imageChoices=(pool||[]).slice(0,3).map(makeCandidate).filter(v=>{if(!v||seenImages.has(v.slide.image))return false;seenImages.add(v.slide.image);return true});
     if(imageChoices.length){
      // Unconfirmed alternatives must not reserve assets for later slides.
      assetId=imageChoices[0].id;
      next=imageChoices[0].slide;nextOptions=imageChoices[0].options;caption=imageChoices[0].caption;
     }
    }
   }
   if(!next&&mode==='commons'&&onlineSearches<Math.min(8,limit*2)&&onlineDownloads<Math.min(16,limit*3)){
    const source=window.PresentationOpenSources;
    try{
     if(!source?.searchSlideImages)throw Error('Поиск изображений недоступен.');
     if(!source.commonsSearchTerms(s.heading))continue;
     onlineSearches++;
     status('Слайд '+(i+1)+': поиск свободных иллюстраций…');
     const found=await source.searchSlideImages(s);
     if(!current())return null;
     for(const info of found.slice(0,3)){
      if(session.stop||!current()||onlineDownloads>=Math.min(16,limit*3))break;
      const id='commons:'+info.fileUrl;
      if(used.has(id))continue;
      try{
       let image=onlineCache.get(id);
       if(!image){
        onlineDownloads++;
        const blob=await source.downloadIllustration(info);
        if(!current())return null;
        image=await encodeLocalPhoto(blob,960,700000);
        if(!current())return null;
        if(!validImage(image.data))throw Error('Не удалось встроить изображение.');
        if(onlineCache.size<8&&[...onlineCache.values()].reduce((n,v)=>n+v.data.length,0)+image.data.length<=BUDGET)onlineCache.set(id,image);
       }
       if(chars+image.data.length>BUDGET||usedBitmaps.has(image.data)||imageChoices.some(v=>v.slide.image===image.data))continue;
       // Preserve the text source separately from the image attribution.
       // Do not truncate notes: refuse if the full license record will not fit.
       const attribution='Иллюстрация Wikimedia Commons: '+info.title+'\nАвтор: '+info.author+'\nЛицензия: '+info.license+' — '+info.licenseUrl+'\nСтраница файла: '+info.fileUrl+'\nИзображение уменьшено для размещения. Подбор по метаданным; не доказательство утверждения.';
       const notes=[s.notes,attribution].filter(Boolean).join('\n\n');
       if(notes.length>10000)continue;
       const candidate={...s,layout:'image',image:image.data,imageAlt:clean(info.title+' · '+info.author+' · '+info.license,200),notes};
       const options=alternatives(candidate,deck.theme,i);
       if(!options.length)continue;
       imageChoices.push({id,label:info.title,slide:candidate,options,caption:attribution});
      }catch(e){if(!current())return null;errors.push('Слайд '+(i+1)+': не удалось встроить найденную иллюстрацию.')}
     }
     if(imageChoices.length){
      assetId=imageChoices[0].id;next=imageChoices[0].slide;nextOptions=imageChoices[0].options;caption=imageChoices[0].caption;
     }
    }catch(e){if(!current())return null;errors.push('Слайд '+(i+1)+': '+(e.message||'поиск недоступен'))}
   }
   if(!next&&ready&&attempts<limit){attempts++;status(`Слайд ${i+1}: локальная генерация (${attempts} из ${limit})…`);try{
    const direction=imageArtDirection(s,deck.theme,style,genre,shape);
    const out=await api('/api/image/generate',{prompt:direction.prompt,shape:direction.shape,steps:20,seed:null});
    if(!current())return null;
    if(!validImage(out.image)||!Number.isInteger(out.width)||!Number.isInteger(out.height)||out.width<1||out.height<1||!Number.isInteger(out.seed)||out.seed<0||out.seed>=2**32)throw Error('Некорректное изображение');
    const candidate={...s,layout:'image',image:out.image,imageAlt:'Синтетическая иллюстрация · локальная модель · seed '+out.seed};if(usedBitmaps.has(out.image))throw Error('Модель вернула уже использованное изображение.');if(chars+out.image.length>BUDGET)throw Error('Превышен лимит данных изображений');const options=alternatives(candidate,deck.theme,i);if(!options.length)throw Error('Ни одна композиция не прошла проверку размещения');next=candidate;nextOptions=options;usedBitmaps.add(out.image);caption=candidate.imageAlt+' · '+direction.label;
   }catch(e){errors.push(`Слайд ${i+1}: ${e.message||'ошибка генерации'}`);}}
   if(!next||!nextOptions.length)continue;
   chars+=imageChoices.length?Math.max(...imageChoices.map(v=>v.slide.image.length)):next.image.length;
   const card=E('section','designPreviewCard'),label=E('label'),check=E('input'),layout=E('select'),preview=E('div');
   check.type='checkbox';check.checked=!imageChoices.length;label.append(check,document.createTextNode(` Слайд ${i+1}: ${s.heading}`));
   layout.setAttribute('aria-label','Композиция слайда '+(i+1));layout.className='creationImageLayout';
   let choices=[];const row={i,next,check,assetId},credit=E('p','muted',caption);
   check.onchange=updateSelection;
   function show(){row.next=choices[Number(layout.value)].slide;preview.replaceChildren(renderSlide({...row.next,theme:row.next.theme||deck.theme},i))}
   function setImage(s,creditText,options){choices=options;layout.replaceChildren();const preferred=recommendImageLayout(s,choices,i);choices.forEach((v,j)=>layout.append(new Option(v.label+(j===preferred?' · рекомендуется':''),String(j))));layout.value=String(composition==='adaptive'?preferred:0);credit.textContent=creditText+(choices.some(v=>v.label==='Исходная композиция')?'':' · Стандартный макет не прошёл проверку; показаны подходящие альтернативы.');show()}
   card.append(label);
   if(imageChoices.length){
    const select=E('select');select.className='creationImageChoice';select.setAttribute('aria-label','Выбор изображения для слайда '+(i+1));
    imageChoices.forEach((v,j)=>select.append(new Option(v.label,String(j))));
    select.onchange=()=>{const v=imageChoices[Number(select.value)];row.assetId=v.id;setImage(v.slide,v.caption,v.options);check.checked=true;updateSelection()};
    card.append(E('p','muted',mode==='commons'?'Проверьте соответствие фотографии тезису и условия лицензии. Выберите изображение и отметьте слайд.':'Требуется ручной выбор: совпадения неоднозначны, лучший вариант не помещается или подходит другому слайду. Выберите изображение и отметьте слайд.'),select);
   }
   layout.onchange=show;setImage(next,caption,nextOptions);card.append(layout,preview,credit);card.dataset.slideIndex=String(i);list.append(card);rows.push(row);
  }
  if(!current())return null;
  // Generation order may differ from presentation order. Review always follows the deck.
  [...list.children].sort((a,b)=>Number(a.dataset.slideIndex)-Number(b.dataset.slideIndex)).forEach(card=>list.append(card));
  stopButton.disabled=true;skip.disabled=false;reviewStatus=[`Предложено иллюстраций: ${rows.length} из ${limit}; подходящих слайдов: ${entries.length}. Общий лимит данных изображений: 2 МБ. ${session.stop?'Очередь остановлена. ':''}Проверьте изображения; исходный проект ещё не изменён.`,...errors].join('\n');reviewReady=true;updateSelection();
  return await new Promise(resolve=>{session.resolve=resolve;const finish=use=>{if(use&&selectedImageConflicts(rows,existing).length){updateSelection();return;}if(!current()){by('genmsg').textContent='Настройки или проект изменились. Повторите создание.';resolve(null);return;}const selected=use?rows.filter(r=>r.check.checked):[];const result=validate({...deck,slides:deck.slides.map((s,i)=>selected.find(r=>r.i===i)?.next||s)});resolve({deck:result,report:`Иллюстрации: добавлено ${selected.length}, замечаний ${errors.length}. Синтетические изображения не подтверждают факты.`});};accept.onclick=()=>finish(true);skip.onclick=()=>finish(false);});
 }finally{active=null;window.creationImagesBusy=false;for(const [el,value] of disabled)el.disabled=value;panel.hidden=true;list.replaceChildren();accept.onclick=skip.onclick=null;accept.disabled=skip.disabled=stopButton.disabled=true;}
};
})();
