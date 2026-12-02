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
 // A bounded encyclopedic lookup, independent of the model. Only explicit
 // search terms go to Wikipedia; no conversation, notes or slide contents.
 async function searchArticles(search,fetcher=globalThis.fetch,signal){
  const words=String(search||'').trim();
  if(!words||words.length>180)throw Error('Введите поисковые слова длиной до 180 символов.');
  const fetchWithSignal=(url,options)=>fetcher(url,signal?{...options,signal:AbortSignal.any([signal,options.signal])}:options);
  const data=await query({generator:'search',gsrsearch:words,gsrnamespace:0,gsrlimit:4,prop:'extracts|pageprops',exintro:1,explaintext:1,exchars:1000,exlimit:4},fetchWithSignal);
  if(signal?.aborted)throw Error('Поиск отменён.');
  const pages=Array.isArray(data.pages)?data.pages.slice(0,8):[];
  const result=[],seen=new Set(),terms=key(words).split(' ').filter(w=>w.length>=4).slice(0,12);
  for(const p of pages.sort((a,b)=>(Number.isSafeInteger(a?.index)?a.index:999)-(Number.isSafeInteger(b?.index)?b.index:999))){
   if(!p||p.missing||p.ns!==0||!Number.isSafeInteger(p.pageid)||p.pageid<=0||seen.has(p.pageid)||typeof p.title!=='string'||!p.title.trim()||p.title.length>180||Object.hasOwn(p.pageprops||{},'disambiguation')||typeof p.extract!=='string')continue;
   seen.add(p.pageid);
   const options=excerpts(p.extract.slice(0,3000));
   if(!options.length)continue;
   const score=v=>terms.reduce((n,w)=>n+Number(key(v.body).includes(w)),0);
   options.sort((a,b)=>score(b)-score(a));
   const body=options[0].body;
   if(!terms.some(w=>key(p.title+' '+body).includes(w))&&terms.length)continue;
   result.push({pageId:p.pageid,title:p.title,excerpt:body,accessed:new Date().toISOString().slice(0,10)});
   if(result.length>=4)break;
  }
  return result;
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
 // CommonsMetadata labels may depend on language and license version.
 // Validate the canonical license URL as well as the human-readable label.
 const imageProps={prop:'imageinfo',iiprop:'url|mime|size|extmetadata',iiurlwidth:800,iiextmetadatalanguage:'en',iiextmetadatafilter:'Artist|LicenseShortName|LicenseUrl|Restrictions|Copyrighted|ImageDescription'};
 function canonicalLicense(label,url,copyrighted){
  const name=String(label||'').trim().replace(/\s+/gu,' ').toUpperCase();
  let u=null;
  try{u=new URL(String(url||''));}catch{}
  const match=name.match(/^CC\s+BY(?:[- ]SA)?\s+(1\.0|2\.0|2\.5|3\.0|4\.0)$/u);
  if(match){
   const path='/licenses/'+(name.includes('SA')?'by-sa':'by')+'/'+match[1]+'/';
   if(!u||!['http:','https:'].includes(u.protocol)||u.hostname!=='creativecommons.org'||u.port||u.username||u.password||u.search||u.hash||u.pathname.replace(/\/?$/u,'/')!==path)return null;
   return {license:'CC '+(name.includes('SA')?'BY-SA':'BY')+' '+match[1],licenseUrl:'https://creativecommons.org'+path};
  }
  if(name==='CC0 1.0'){
   if(!u||u.origin!=='https://creativecommons.org'||u.pathname.replace(/\/?$/u,'/')!=='/publicdomain/zero/1.0/'||u.search||u.hash||u.username||u.password)return null;
   return {license:'CC0 1.0',licenseUrl:'https://creativecommons.org/publicdomain/zero/1.0/'};
  }
  if(name==='PUBLIC DOMAIN'){
   // An explicit public-domain label plus the canonical mark is sufficient;
   // an absent URL or Commons help URL additionally needs a negative
   // Copyrighted flag. Never guess public domain from a missing field.
   const mark=u&&u.origin==='https://creativecommons.org'&&u.pathname.replace(/\/?$/u,'/')==='/publicdomain/mark/1.0/'&&!u.search&&!u.hash&&!u.username&&!u.password;
   const help=u&&u.origin==='https://commons.wikimedia.org'&&u.pathname==='/wiki/Help:Public_domain'&&!u.search&&!u.hash&&!u.username&&!u.password;
   if(mark||((!String(url||'').trim()||help)&&String(copyrighted).toLowerCase()==='false'))return {license:'Public domain',licenseUrl:'https://creativecommons.org/publicdomain/mark/1.0/'};
  }
  return null;
 }
 // Wikimedia migrated thumbnail delivery to thumb.wikimedia.org in 2026.
 // https://wikitech.wikimedia.org/wiki/Thumbor
 function trustedMediaUrl(value){
  let u;try{u=new URL(value)}catch{return null}
  if(u.protocol!=='https:'||u.port||u.username||u.password||u.hash)return null;
  const thumb=u.hostname==='thumb.wikimedia.org',original=u.hostname==='upload.wikimedia.org';
  if(!thumb&&!original)return null;
  if(!u.pathname.startsWith(thumb?'/wikipedia/commons/thumb/':'/wikipedia/commons/'))return null;
  // Only serve static raster file paths, with no supplied query parameters.
  // API-provided query suffixes are discarded rather than forwarded.
  if(!/\.(?:jpe?g|png|webp)$/iu.test(u.pathname))return null;
  u.search='';
  return u.href;
 }
 function imageMetadata(page,requested,diagnostic=()=>{}){
  const reject=(reason,detail={})=>{diagnostic({title:requested,reason,...detail});return null};
  const info=page?.imageinfo?.[0],m=info?.extmetadata||{};
  if(!page)return reject('missing-page');
  if(!info||page.missing)return reject('missing-imageinfo',{returnedTitle:String(page.title||'')});
  if(!page.title?.startsWith('File:')||key(page.title.slice(5))!==key(requested))return reject('file-name-mismatch',{returnedTitle:String(page.title||'')});
  const label=metadataText(m.LicenseShortName?.value),author=metadataText(m.Artist?.value);
  if(!author||author.length>600)return reject('missing-or-oversize-author');
  const restrictions=metadataText(m.Restrictions?.value);
  if(restrictions&&!/^(?:none|no restrictions|\[\])$/iu.test(restrictions))return reject('reuse-restricted',{restrictions:restrictions.slice(0,200)});
  const licensed=canonicalLicense(label,m.LicenseUrl?.value,m.Copyrighted?.value);
  if(!licensed)return reject('unsupported-license',{license:label.slice(0,100),licenseUrl:String(m.LicenseUrl?.value||'').slice(0,250)});
  if(!['image/jpeg','image/png','image/webp'].includes(info.mime))return reject('unsupported-mime',{mime:String(info.mime||'')});
  let u;try{u=new URL(info.thumburl||info.url)}catch{return reject('missing-image-url')}
  const mediaUrl=trustedMediaUrl(u.href);
  if(!mediaUrl)return reject('untrusted-image-url',{origin:u.origin,path:u.pathname.slice(0,160)});
  const title=page.title.slice(5);
  return {title,author,...licensed,description:metadataText(m.ImageDescription?.value).slice(0,1000),url:mediaUrl,fileUrl:'https://commons.wikimedia.org/wiki/'+encodeURIComponent('File:'+title.replace(/ /gu,'_'))};
 }
 async function findIllustration(article,fetcher=globalThis.fetch){
  const name=String(article?.imageName||'');
  if(!name||name.length>240||/[\r\n|]/u.test(name))return null;
  const data=await query({titles:'File:'+name,...imageProps},fetcher,true);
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
  const data=await query({titles:names.map(n=>'File:'+n).join('|'),...imageProps},fetcher,true);
  const pagesByName=new Map((data.pages||[]).filter(p=>typeof p.title==='string').map(p=>[key(p.title.replace(/^File:/iu,'')),p]));
  const rejected=[];
  const valid=names.map(n=>imageMetadata(pagesByName.get(key(n)),n,d=>rejected.push(d))).filter(Boolean);
  for(const detail of rejected)imageDiagnostic('image-metadata-rejected',detail);
  imageDiagnostic('licensed-images',{count:valid.length});
  return valid.slice(0,3);
 }
 // Read article wikitext only as data. Never render its markup or execute
 // templates. Track which sections explicitly contain each eligible file.
 function articleImageSections(wikitext,names){
  const wanted=new Map(names.map(n=>[key(n),n])),found=new Map();
  let section='';
  for(const raw of String(wikitext||'').slice(0,1000000).split(/\r?\n/u)){
   const h=raw.match(/^(={2,6})\s*(.*?)\s*\1\s*$/u);
   if(h){section=key(h[2].replace(/\[\[([^\]|]+)\|([^\]]+)\]\]/gu,'$2').replace(/\[\[|\]\]/gu,''));continue}
   // Standard file links, gallery entries, and infobox image filename fields.
   const refs=[...raw.matchAll(/(?:\[\[|^\s*)(?:File|Image|Файл|Изображение):\s*([^|\]\n]{1,240}\.(?:jpe?g|png|webp))(?=\s*[|\]]|\s*$)/giu)].map(m=>m[1]);
   const field=raw.match(/^\s*\|\s*(?:image|image_name|image_file|фото|изображение|картинка|файл)\s*=\s*([^{}\[\]|]{1,240}\.(?:jpe?g|png|webp))\s*$/iu);
   if(field)refs.push(field[1]);
   for(const name of refs){
    const k=key(name);if(!wanted.has(k))continue;
    if(!found.has(k))found.set(k,new Set());
    found.get(k).add(section);
   }
  }
  return new Map([...found].map(([k,v])=>[k,[...v]]));
 }
 async function loadImageSections(article,candidates,fetcher=globalThis.fetch){
  if(!candidates.length)return new Map();
  try{
   const u=new URL(endpoint);
   for(const [k,v] of Object.entries({action:'parse',pageid:article.id,prop:'wikitext',format:'json',formatversion:2,origin:'*'}))u.searchParams.set(k,String(v));
   const response=await fetcher(u.href,{credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(15000)});
   if(!response.ok)throw Error('Источник недоступен');
   const d=await response.json(),raw=d?.parse?.wikitext;
   if(typeof raw!=='string')return new Map();
   return articleImageSections(raw,candidates.map(c=>c.title));
  }catch(e){imageDiagnostic('image-section-context-unavailable',{message:String(e.message||e)});return new Map()}
 }
 const COMMON_IMAGE_WORDS=new Set(['image','photo','picture','photograph','file','commons','wikimedia','cropped','view','jpg','jpeg','png','webp','фото','изображение','фотография','вид','файл','слайд','тема','раздел','часть','история','описание','общий','основной','краткий','введение','выводы','это','который','исследование','исследования','результаты','анализ','данные','данных','доклад','заключение','презентация','research','analysis','results','report','data','методика','сведения','информация','information','overview']);
 function imageWords(value){
  return new Set(key(value).split(' ').filter(w=>w.length>=4&&!COMMON_IMAGE_WORDS.has(w)&&!/^\d+$/u.test(w)));
 }
 function matchesImageWord(word,set){
  if(set.has(word))return true;
  if(!/^[а-яё]{5,}$/iu.test(word))return false;
  for(const candidate of set){if(!/^[а-яё]{5,}$/iu.test(candidate))continue;const shorter=word.length<candidate.length?word:candidate,longer=word.length<candidate.length?candidate:word;if(longer.length-shorter.length<=3&&longer.startsWith(shorter))return true}
  return false;
 }
 function imageRelevance(info,slot,article,sections){
  const heading=key(slot.s.heading).replace(/\s+\d+$/u,'');
  const locations=sections.get(key(info.title))||[];
  const explicit=locations.some(v=>v&&v===heading)||locations.includes('')&&heading==='о теме';
  if(explicit)return {score:120,kind:'section',words:[]};
  const base=imageWords(article.title),img=imageWords(info.title+' '+(info.description||''));
  const head=imageWords(slot.s.heading),body=imageWords(slot.s.body);
  // Count distinct concepts, not repeated grammatical forms.
  const pairs=[];
  for(const [words,isHead] of [[head,true],[body,false]])for(const q of words)for(const v of img){
   if(matchesImageWord(v,base)||matchesImageWord(q,base)||!matchesImageWord(q,new Set([v])))continue;
   pairs.push({q,v,isHead,exact:q===v});
  }
  pairs.sort((a,b)=>Number(b.isHead)-Number(a.isHead)||Number(b.exact)-Number(a.exact)||a.q.localeCompare(b.q,'ru')||a.v.localeCompare(b.v,'ru'));
  const usedQ=new Set(),usedV=new Set(),hits=[];
  for(const pair of pairs){
   if(matchesImageWord(pair.q,usedQ)||matchesImageWord(pair.v,usedV))continue;
   usedQ.add(pair.q);usedV.add(pair.v);hits.push(pair);
  }
  const headingHits=hits.filter(v=>v.isHead).length;
  const strong=hits.some(v=>v.exact)&&(headingHits>=1&&hits.length>=2||hits.length>=3);
  return {score:strong?Math.min(90,35+headingHits*15+hits.length*5):0,kind:strong?'metadata':'general',words:strong?hits.map(v=>v.q):[]};
 }
 // Independent image search, explicitly enabled by the visitor. The search
 // request contains only bounded words from the slide heading, not its body.
 function commonsSearchTerms(heading){
  return [...imageWords(heading)].filter(w=>!['исследование','результаты','анализ','данные','доклад','заключение','презентация','research','analysis','results','report','data'].includes(w)).slice(0,6).join(' ');
 }
 async function searchSlideImages(slide,fetcher=globalThis.fetch){
  const search=commonsSearchTerms(slide?.heading);
  if(!search||search.length>180)return [];
  const data=await query({generator:'search',gsrsearch:search,gsrnamespace:6,gsrlimit:12,...imageProps},fetcher,true);
  const pages=Array.isArray(data.pages)?data.pages.slice(0,12):[];
  const result=[],seen=new Set();
  for(const page of pages){
   const name=typeof page?.title==='string'&&page.title.startsWith('File:')?page.title.slice(5):'';
   if(!articleImageNames({imageName:name},[]).length||seen.has(key(name)))continue;
   seen.add(key(name));
   const info=imageMetadata(page,name);if(!info)continue;
   const match=imageRelevance(info,{s:slide},{title:''},new Map());
   if(match.kind!=='metadata')continue;
   result.push({...info,match});
  }
  return result.sort((a,b)=>b.match.score-a.match.score||a.title.localeCompare(b.title,'ru')).slice(0,3);
 }
 async function downloadIllustration(info,fetcher=globalThis.fetch){
  const url=trustedMediaUrl(info.url);
  if(!url)throw Error('Недопустимый адрес иллюстрации.');
  const response=await fetcher(url,{credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',signal:AbortSignal.timeout(20000)});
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
 // Spread a small number of different article illustrations through the deck.
 // Avoid forcing an image onto every slide or suggesting it proves the text.
 function illustrationLimit(n){return n>=15?3:n>=10?2:1}
 function orderIllustrationSlots(slots,n,used,index,limit,relevance=()=>({score:0})){
  const target=1+Math.round((n-2)*(index+.5)/limit);
  return slots.filter(v=>!used.has(v.i)).sort((a,b)=>{
   const score=v=>Math.abs(v.i-target)*35+v.s.body.length*.2;
   return (relevance(b).score-relevance(a).score)||score(a)-score(b)||a.i-b.i;
  });
 }
 async function illustrateDeck(deck,article,theme,active=()=>true){
  const candidates=await findIllustrations(article);
  if(!candidates.length||!active())return {deck,added:false};
  const slots=deck.slides.map((s,i)=>({s,i})).filter(({s,i})=>i>0&&s.layout==='body'&&s.body.length<=320&&!s.image&&!s.elements?.length&&!window.creationIllustrationProtected?.(s));
  const limit=illustrationLimit(deck.slides.length),usedSlots=new Set(),usedImages=new Set(),slides=deck.slides.slice();
  // Include pre-existing image objects as well as ordinary image slides.
  const usedBitmaps=new Set(deck.slides.flatMap(s=>[s.image,...(s.elements||[]).filter(o=>o.kind==='photo').map(o=>o.image)]).filter(v=>v&&validImage(v)));
  const sections=await loadImageSections(article,candidates);
  if(!active())return {deck,added:false,count:0};
  imageDiagnostic('image-section-context',{matchedFiles:sections.size});
  const priority=info=>Math.max(0,...slots.map(slot=>imageRelevance(info,slot,article,sections).score));
  candidates.sort((a,b)=>priority(b)-priority(a));
  imageDiagnostic('available-layout-slots',{count:slots.length,limit});
  for(const info of candidates){
   if(!active())return {deck,added:false,count:0};
   if(usedSlots.size>=limit||usedSlots.size>=slots.length)break;
   if(usedImages.has(key(info.title)))continue;
   let image;
   try{
    const blob=await downloadIllustration(info);
    if(!active())break;
    image=await encodeLocalPhoto(blob,960,700000);
    if(!validImage(image.data))throw Error('Не удалось встроить изображение.');
    if(usedBitmaps.has(image.data)){imageDiagnostic('duplicate-image-skipped',{title:info.title});continue}
    imageDiagnostic('image-downloaded',{title:info.title,width:image.width,height:image.height});
   }catch(e){imageDiagnostic('image-download-failed',{title:info.title,message:String(e.message||e)});continue}
   const relevance=slot=>imageRelevance(info,slot,article,sections);
   for(const {s,i} of orderIllustrationSlots(slots,deck.slides.length,usedSlots,usedSlots.size,limit,relevance).slice(0,5)){
    if(!active())return {deck,added:false,count:0};
    const match=relevance({s,i});
    const relation=match.kind==='section'?'Изображение размещено в соответствующем разделе исходной статьи.':match.kind==='metadata'?'Подобрано по совпадениям в названии и описании; проверьте соответствие тезису.':'Общая иллюстрация к теме статьи, не к конкретному утверждению.';
    const credit=relation+'\nИллюстрация к исходной статье: '+info.title+'\nАвтор: '+info.author+'\nЛицензия: '+info.license+' — '+info.licenseUrl+'\nСтраница файла: '+info.fileUrl+'\nИзображение уменьшено для размещения на слайде; не является самостоятельным доказательством тезиса.';
    const notes=[s.notes,credit].filter(Boolean).join('\n\n');
    // Keep the text source intact; the full image credit belongs in notes.
    // If attribution would overflow the project schema, decline this slot.
    if(notes.length>10000)continue;
    const candidate={...s,layout:'image',image:image.data,imageAlt:((match.kind==='general'?'Общая иллюстрация к теме: ':'Иллюстрация к разделу статьи: ')+info.title).slice(0,200),notes};
    const options=window.creationImageAlternatives?.(candidate,theme,i)||[];
    if(!options.length){imageDiagnostic('layout-rejected',{slide:i+1,bodyLength:s.body.length});continue}
    const preferred=window.recommendCreationImageLayout?.(candidate,options,i)??0;
    const next=options[preferred]?.slide||options[0].slide;
    imageDiagnostic('illustration-embedded',{slide:i+1,title:info.title,layout:next.layout,relation:match.kind});
    slides[i]=next;usedSlots.add(i);usedImages.add(key(info.title));usedBitmaps.add(image.data);break;
   }
  }
  if(!active())return {deck,added:false,count:0};
  return {deck:usedSlots.size?{...deck,slides}:deck,added:usedSlots.size>0,count:usedSlots.size};
 }
 window.PresentationOpenSources={findArticle,searchArticles,buildDeck,excerpts,key,canonicalLicense,trustedMediaUrl,imageMetadata,findIllustration,findIllustrations,articleImageNames,articleImageSections,imageRelevance,loadImageSections,downloadIllustration,illustrationLimit,orderIllustrationSlots,illustrateDeck,commonsSearchTerms,searchSlideImages};
})();
