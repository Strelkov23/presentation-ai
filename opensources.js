'use strict';
(()=>{
 const endpoint='https://ru.wikipedia.org/w/api.php';
 const LICENSE='CC BY-SA 4.0 — https://creativecommons.org/licenses/by-sa/4.0/';
 const key=value=>String(value||'').normalize('NFKC').toLocaleLowerCase('ru').replace(/ё/g,'е').replace(/[^\p{L}\p{N}]+/gu,' ').trim();
 async function query(params,fetcher,commons=false){
  const u=new URL(commons?'https://commons.wikimedia.org/w/api.php':endpoint);
  for(const [k,v] of Object.entries({action:'query',format:'json',formatversion:2,origin:'*',...params}))u.searchParams.set(k,String(v));
  let response;try{response=await fetcher(u.href,{credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(20000)})}catch{throw Error('Нет доступа к Википедии. Проверьте интернет или используйте собственный материал.')}
  if(!response.ok)throw Error('Источник временно недоступен.');
  const d=await response.json();
  if(d?.error)throw Error('Источник не вернул данные.');
  return d.query||{};
 }
 async function findArticle(topic,fetcher=globalThis.fetch){
  const text=String(topic||'').trim();
  if(!text||text.length>180)throw Error('Укажите тему длиной до 180 символов.');
  const search=await query({list:'search',srsearch:text,srnamespace:0,srlimit:5,srprop:''},fetcher);
  const rows=(search.search||[]).filter(s=>Number.isSafeInteger(s.pageid)&&s.pageid>0&&typeof s.title==='string');
  if(!rows.length)throw Error('По теме не найдено статей.');
  const exact=rows.find(s=>key(s.title)===key(text)),chosen=exact||rows[0];
  const info=await query({pageids:chosen.pageid,prop:'extracts|pageprops|info|pageimages',explaintext:1,exsectionformat:'wiki',inprop:'url',exlimit:1,piprop:'name',pilicense:'free'},fetcher);
  const p=info.pages?.[0];
  if(!p||p.missing||p.pageid!==chosen.pageid||Object.hasOwn(p.pageprops||{},'disambiguation')||typeof p.extract!=='string'||p.extract.trim().length<80)throw Error('Статья неоднозначна или не содержит достаточно текста. Уточните тему.');
  return {id:p.pageid,title:p.title,extract:p.extract,url:'https://ru.wikipedia.org/?curid='+p.pageid,accessed:new Date().toISOString().slice(0,10),imageName:typeof p.pageimage==='string'?p.pageimage:''};
 }
 function excerpts(extract){
  const sections=[];let current={heading:'',paragraphs:[]};
  const flush=()=>{if(current.paragraphs.length)sections.push(current)};
  for(const raw of String(extract||'').split(/\r?\n/u)){
   const line=raw.trim();if(!line)continue;
   const h=line.match(/^={2,6}\s*(.*?)\s*={2,6}$/u);
   if(h){flush();current={heading:h[1],paragraphs:[]};continue}
   if(/^(?:см\. также|ссылки|литература|примечания|библиография|источники|внешние ссылки)$/iu.test(current.heading))continue;
   current.paragraphs.push(line);
  }
  flush();
  const out=[],seen=new Set();
  for(const s of sections){
   for(const paragraph of s.paragraphs){
    const sentences=typeof Intl.Segmenter==='function'?[...new Intl.Segmenter('ru',{granularity:'sentence'}).segment(paragraph)].map(x=>x.segment.trim()):paragraph.match(/[^.!?]+[.!?]+(?:["»”)]?)/gu)||[];
    let buffer='';
    const add=body=>{
     const k=key(body);
     if(body.length<75||body.length>320||k.length<55||seen.has(k)||!/[.!?…]["»”)]?$/u.test(body))return;
     seen.add(k);out.push({heading:s.heading,body});
    };
    for(const sentence of sentences){
     if(!/[.!?…]["»”)]?$/u.test(sentence)||sentence.length>320)continue;
     if(buffer&&buffer.length+1+sentence.length>300){add(buffer);buffer=''}
     buffer+=(buffer?' ':'')+sentence;
    }
    if(buffer)add(buffer);
   }
  }
  return out;
 }
 function buildDeck(topic,article,count){
  if(![5,10,15,20].includes(Number(count))||!Number.isSafeInteger(article?.id)||article.id<=0||typeof article.title!=='string')throw Error('Некорректный источник.');
  const url='https://ru.wikipedia.org/?curid='+article.id;
  const material=excerpts(article.extract),limit=Number(count)-1;
  if(material.length<2)throw Error('Недостаточно законченных фрагментов для презентации. Уточните тему или добавьте материал.');
  // Spread selections over sections, keeping the original reading order.
  const groups=new Map();
  material.forEach((v,i)=>{const k=v.heading||'Введение';if(!groups.has(k))groups.set(k,[]);groups.get(k).push({v,i})});
  const chosen=[];
  const bins=[...groups.values()];
  for(let depth=0;chosen.length<limit&&bins.some(a=>a.length>depth);depth++)for(const g of bins){if(g[depth]&&chosen.length<limit)chosen.push(g[depth])}
  chosen.sort((a,b)=>a.i-b.i);
  const slideSource='Википедия · '+article.title.slice(0,70)+' · '+url;
  const credit='Авторы статьи «'+article.title+'» в русской Википедии.\n'+url+'\nЛицензия текста: '+LICENSE+'\nПолучено: '+String(article.accessed||'не указано')+'.\nВыбранные выдержки; источник может содержать ошибки.';
  const slides=[{layout:'title',heading:String(topic).slice(0,180),body:'Конспект по статье «'+article.title.slice(0,110)+'»',source:slideSource,notes:credit,kicker:''}];
  const headingCount=new Map();
  for(const {v} of chosen){
   const section=v.heading||'О теме';
   const n=(headingCount.get(section)||0)+1;headingCount.set(section,n);
   slides.push({layout:'body',heading:section.slice(0,85)+(n>1?' · '+n:''),body:v.body,notes:credit+'\n\nВыдержка:\n'+v.body,source:slideSource,kicker:''});
  }
  return {slides,available:material.length};
 }
 // Use only the lead image selected by the source article, and only Commons
 // files with explicit, supported licensing. No arbitrary image URLs.
 function metadataText(value){
  const s=String(value||'');
  if(typeof DOMParser==='function'){
   const doc=new DOMParser().parseFromString(s,'text/html');
   for(const node of doc.querySelectorAll('script,style'))node.remove();
   return (doc.body.textContent||'').replace(/\s+/gu,' ').trim();
  }
  return s.replace(/<[^>]*>/gu,' ').replace(/\s+/gu,' ').trim();
 }
 function imageMetadata(page,requested){
  const info=page?.imageinfo?.[0],m=info?.extmetadata||{};
  if(!info||page.missing||!page.title?.startsWith('File:')||key(page.title.slice(5))!==key(requested))return null;
  const license=metadataText(m.LicenseShortName?.value),author=metadataText(m.Artist?.value);
  if(!['CC BY 4.0','CC BY-SA 4.0','CC BY 3.0','CC BY-SA 3.0','CC0 1.0','Public domain'].includes(license)||!author||author.length>600)return null;
  if(metadataText(m.Restrictions?.value))return null;
  const expected={
   'CC BY 4.0':'https://creativecommons.org/licenses/by/4.0/',
   'CC BY-SA 4.0':'https://creativecommons.org/licenses/by-sa/4.0/',
   'CC BY 3.0':'https://creativecommons.org/licenses/by/3.0/',
   'CC BY-SA 3.0':'https://creativecommons.org/licenses/by-sa/3.0/',
   'CC0 1.0':'https://creativecommons.org/publicdomain/zero/1.0/',
   'Public domain':'https://creativecommons.org/publicdomain/mark/1.0/'
  }[license];
  let supplied=String(m.LicenseUrl?.value||'').replace(/^http:/u,'https:').replace(/\/?$/u,'/');
  if(supplied!==expected&&!(license==='Public domain'&&!supplied.replace(/\//gu,'')))return null;
  if(!['image/jpeg','image/png','image/webp'].includes(info.mime))return null;
  let u;try{u=new URL(info.thumburl||info.url)}catch{return null}
  if(u.origin!=='https://upload.wikimedia.org'||!u.pathname.startsWith('/wikipedia/commons/')||u.username||u.password||u.search||u.hash)return null;
  const title=page.title.slice(5);
  return {title,author,license,licenseUrl:expected,url:u.href,fileUrl:'https://commons.wikimedia.org/wiki/'+encodeURIComponent('File:'+title.replace(/ /gu,'_'))};
 }
 async function findIllustration(article,fetcher=globalThis.fetch){
  const name=String(article?.imageName||'');
  if(!name||name.length>240||/[\r\n|]/u.test(name))return null;
  const data=await query({titles:'File:'+name,prop:'imageinfo',iiprop:'url|mime|size|extmetadata',iiurlwidth:960},fetcher,true);
  return imageMetadata(data.pages?.[0],name);
 }
 // Expand only to photographs actually linked from the chosen article.
 // Prefer its lead image, then a bounded list of other raster illustrations.
 function articleImageNames(article,pages){
  const first=String(article?.imageName||''),names=[first,...(pages?.[0]?.images||[]).map(v=>String(v.title||'').replace(/^(?:File|Файл|Image|Изображение):/iu,''))];
  const seen=new Set(),out=[];
  for(const name of names){
   if(!name||name.length>240||/[\r\n|]/u.test(name)||!/\.(?:jpe?g|png|webp)$/iu.test(name)||/(?:^|[ _.-])(?:logo|icon|flag|symbol|pictogram|commons-logo|wikimedia-logo|ambox|логотип|иконка|флаг)(?:[ _.-]|$)/iu.test(name))continue;
   const k=key(name);if(seen.has(k))continue;seen.add(k);out.push(name);
   if(out.length>=12)break;
  }
  return out;
 }
 const imageDiagnostic=(stage,detail={})=>window.PresentationOpenSources?.onDiagnostic?.({stage,...detail});
 async function findIllustrations(article,fetcher=globalThis.fetch){
  let pages=[];
  try{
   const linked=await query({pageids:article.id,prop:'images',imlimit:30},fetcher);
   pages=linked.pages||[];
  }catch(e){imageDiagnostic('article-images-unavailable',{message:String(e.message||e)})}
  const names=articleImageNames(article,pages);
  imageDiagnostic('article-images',{count:names.length});
  if(!names.length)return [];
  const data=await query({titles:names.map(n=>'File:'+n).join('|'),prop:'imageinfo',iiprop:'url|mime|size|extmetadata',iiurlwidth:960},fetcher,true);
  const pagesByName=new Map((data.pages||[]).filter(p=>typeof p.title==='string').map(p=>[key(p.title.replace(/^File:/iu,'')),p]));
  const valid=names.map(n=>imageMetadata(pagesByName.get(key(n)),n)).filter(Boolean);
  imageDiagnostic('licensed-images',{count:valid.length});
  return valid.slice(0,3);
 }
 async function downloadIllustration(info,fetcher=globalThis.fetch){
  const u=new URL(info.url);
  if(u.origin!=='https://upload.wikimedia.org'||!u.pathname.startsWith('/wikipedia/commons/'))throw Error('Недопустимый адрес иллюстрации.');
  const response=await fetcher(u.href,{credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',signal:AbortSignal.timeout(20000)});
  if(!response.ok)throw Error('Изображение недоступно.');
  const type=(response.headers.get('content-type')||'').split(';')[0].trim();
  const max=8_000_000;
  if(!['image/jpeg','image/png','image/webp'].includes(type)||Number(response.headers.get('content-length'))>max)throw Error('Файл иллюстрации не подходит.');
  const reader=response.body?.getReader();
  if(!reader)throw Error('Не удалось прочитать изображение.');
  const chunks=[];let total=0;
  try{
   while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>max){await reader.cancel();throw Error('Изображение слишком большое.')}chunks.push(value)}
  }finally{reader.releaseLock()}
  if(!total)throw Error('Пустое изображение.');
  return new Blob(chunks,{type});
 }
 async function illustrateDeck(deck,article,theme,active=()=>true){
  const candidates=await findIllustrations(article);
  if(!candidates.length||!active())return {deck,added:false};
  const slots=deck.slides.map((s,i)=>({s,i})).filter(({s,i})=>i>0&&s.layout==='body'&&s.body.length<=320&&!s.image&&!s.elements?.length).sort((a,b)=>a.s.body.length-b.s.body.length||a.i-b.i).slice(0,5);
  imageDiagnostic('available-layout-slots',{count:slots.length});
  for(const info of candidates){
   if(!active())break;
   let image;
   try{
    const blob=await downloadIllustration(info);
    if(!active())break;
    image=await encodeLocalPhoto(blob,960,700000);
    if(!validImage(image.data))throw Error('Не удалось встроить изображение.');
    imageDiagnostic('image-downloaded',{title:info.title,width:image.width,height:image.height});
   }catch(e){imageDiagnostic('image-download-failed',{title:info.title,message:String(e.message||e)});continue}
   for(const {s,i} of slots){
    if(!active())return {deck,added:false};
    const credit='Иллюстрация к исходной статье: '+info.title+'\nАвтор: '+info.author+'\nЛицензия: '+info.license+' — '+info.licenseUrl+'\nСтраница файла: '+info.fileUrl+'\nИзображение уменьшено для размещения на слайде; не является самостоятельным доказательством тезиса.';
    const visible='Википедия · https://ru.wikipedia.org/?curid='+article.id+' · Фото: '+info.author.slice(0,42)+' · '+info.license;
    const candidate={...s,layout:'image',image:image.data,imageAlt:('Иллюстрация к статье: '+info.title).slice(0,200),source:visible.slice(0,160),notes:s.notes+'\n\n'+credit};
    const options=window.creationImageAlternatives?.(candidate,theme,i)||[];
    if(!options.length){imageDiagnostic('layout-rejected',{slide:i+1,bodyLength:s.body.length});continue}
    const preferred=window.recommendCreationImageLayout?.(candidate,options,i)??0;
    const next=options[preferred]?.slide||options[0].slide;
    imageDiagnostic('illustration-embedded',{slide:i+1,title:info.title,layout:next.layout});
    return {deck:{...deck,slides:deck.slides.map((v,j)=>j===i?next:v)},added:true};
   }
  }
  return {deck,added:false};
 }
 window.PresentationOpenSources={findArticle,buildDeck,excerpts,key,imageMetadata,findIllustration,findIllustrations,articleImageNames,downloadIllustration,illustrateDeck};
})();
