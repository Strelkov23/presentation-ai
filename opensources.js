'use strict';
(()=>{
 const endpoint='https://ru.wikipedia.org/w/api.php';
 const LICENSE='CC BY-SA 4.0 — https://creativecommons.org/licenses/by-sa/4.0/';
 const key=value=>String(value||'').normalize('NFKC').toLocaleLowerCase('ru').replace(/ё/g,'е').replace(/[^\p{L}\p{N}]+/gu,' ').trim();
 async function query(params,fetcher){
  const u=new URL(endpoint);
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
  const info=await query({pageids:chosen.pageid,prop:'extracts|pageprops|info',explaintext:1,exsectionformat:'wiki',inprop:'url',exlimit:1},fetcher);
  const p=info.pages?.[0];
  if(!p||p.missing||p.pageid!==chosen.pageid||Object.hasOwn(p.pageprops||{},'disambiguation')||typeof p.extract!=='string'||p.extract.trim().length<80)throw Error('Статья неоднозначна или не содержит достаточно текста. Уточните тему.');
  return {id:p.pageid,title:p.title,extract:p.extract,url:'https://ru.wikipedia.org/?curid='+p.pageid,accessed:new Date().toISOString().slice(0,10)};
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
 window.PresentationOpenSources={findArticle,buildDeck,excerpts,key};
})();
