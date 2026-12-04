'use strict';
(()=>{
 // Build-time configuration only. No URL parameters, storage overrides,
 // redirects or secrets in the static site. Invalid endpoints fail closed.
 function resolveEndpoint(config,page){
  if(config?.enabled!==true||page.protocol!=='https:')return null;
  if(config.apiOrigin===undefined||config.apiOrigin==='')return {base:'/api/public/',credentials:'same-origin',crossOrigin:false};
  const raw=config.apiOrigin;
  if(typeof raw!=='string'||!raw.startsWith('https://')||raw.length>261)return null;
  const host=raw.slice(8),labels=host.split('.');
  if(host.length>253||labels.length<2||!(/^[a-z]/u.test(labels.at(-1)))||
    labels.some(p=>!p||p.length>63||!/^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$/u.test(p)))return null;
  if(raw===page.origin)return {base:'/api/public/',credentials:'same-origin',crossOrigin:false};
  return {base:raw+'/api/public/',credentials:'omit',crossOrigin:true};
 }
 const endpoint=resolveEndpoint(window.PRESENTATION_HOSTED_CONFIG,location),enabled=!!endpoint;
 // The optional operator pilot uses a separate token held only in this tab's
 // JavaScript memory. No local/session storage, URL or project serialization.
 const requiresAccess=!!(endpoint?.crossOrigin&&window.PRESENTATION_HOSTED_CONFIG?.editorPilot===true);
 let controller=null,readyAt=0,statusRequest=null,accessToken='',retryAt=0,quotaReason='',limited=false;
 function cloudError(code,message,retryAfter=0){
  const e=Error(message);e.code=code;e.retryAfter=retryAfter;return e;
 }
 function retrySeconds(){return Math.max(0,Math.ceil((retryAt-Date.now())/1000))}
 function retryMessage(seconds,reason=''){
  if(reason==='daily')return 'Дневной лимит облачного ИИ исчерпан. Попробуйте после обновления квоты или выберите другой способ создания.';
  if(seconds>0&&seconds<=60)return 'ИИ временно ограничил запросы. Повторите через '+seconds+' сек.';
  if(seconds>60)return 'Лимит облачного ИИ исчерпан. Попробуйте позже или выберите другой способ создания.';
  return 'Лимит запросов к ИИ исчерпан или сервис перегружен. Повторите позже.';
 }
 // Retry-After may be delta seconds or an HTTP date. A missing or malformed
 // header still triggers a short local pause, not an automatic paid retry.
 function retryDelay(raw,now=Date.now()){
  const value=typeof raw==='string'?raw.trim():'';
  if(/^\d{1,5}$/u.test(value))return Math.min(86400,Math.max(1,Number(value)));
  if(/^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun), \d{2} [A-Z][a-z]{2} \d{4} \d{2}:\d{2}:\d{2} GMT$/u.test(value)){
   const date=Date.parse(value);if(Number.isFinite(date))return Math.max(1,Math.min(86400,Math.ceil((date-now)/1000)));
  }
  return 5;
 }
 function readinessInvalidated(error){
  // The endpoint is reachable when it reports a bad request, invalid model
  // output or quota. Keep the positive readiness cache for those cases.
  return !['quota','request','output'].includes(error?.code);
 }
 function checkCooldown(){const seconds=retrySeconds();if(seconds)throw cloudError('quota',retryMessage(seconds,quotaReason),seconds)}
 function setAccess(value){
  if(!requiresAccess||controller||statusRequest)return false;
  if(typeof value!=='string'||value&&!/^[A-Za-z0-9_-]{32,128}$/.test(value))return false;
  accessToken=value;readyAt=0;retryAt=0;quotaReason='';limited=false;return true;
 }
 function hasAccess(){return !requiresAccess||!!accessToken}

 const api=async(path,body,signal)=>{
  if(!hasAccess())throw cloudError('access','Для закрытого испытания необходим ключ доступа.');
  if(body)checkCooldown();
  const headers=body?{'Content-Type':'application/json'}:{};
  if(requiresAccess)headers.Authorization='Bearer '+accessToken;
  let response;
  try{
   response=await fetch(endpoint.base+path,{method:body?'POST':'GET',headers,...(body?{body:JSON.stringify(body)}:{}),signal,credentials:endpoint.credentials,mode:endpoint.crossOrigin?'cors':'same-origin',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer'});
  }catch(e){
   if(signal?.aborted)throw e;
   throw cloudError('network','Нет связи с ИИ. Проверьте подключение и повторите запрос.');
  }
  let result=null;
  try{result=await response.json()}catch(e){if(signal?.aborted)throw e}
  if(!response.ok){
   if(response.status===401||response.status===403)throw cloudError('access','Нет доступа к облачному ИИ.');
   if(response.status===429){
    const seconds=retryDelay(response.headers?.get?.('Retry-After'));
    retryAt=Math.max(retryAt,Date.now()+seconds*1000);
    const reason=response.headers?.get?.('X-Quota-Reason');quotaReason=['daily','cooldown'].includes(reason)?reason:'';
    throw cloudError('quota',retryMessage(seconds,quotaReason),seconds);
   }
   if(response.status>=500)throw cloudError('unavailable','ИИ временно недоступен. Повторите запрос позже.');
   const message=typeof result?.error==='string'?result.error.trim():'';
   throw cloudError(response.status===422?'output':'request',message&&message.length<=300?message:'Не удалось выполнить запрос к ИИ.');
  }
  if(!result||typeof result!=='object'||Array.isArray(result))throw cloudError('output','ИИ вернул некорректный ответ.');
  return result;
 };
 async function status(force=true){
  if(!enabled)throw Error('Серверный режим ещё не подключён.');
  // A short positive-only cache avoids redundant readiness round trips.
  // Never cache a failure; the generate endpoint still checks the model.
  if(!force&&readyAt&&Date.now()-readyAt<15000)return true;
  if(statusRequest)return statusRequest;
  statusRequest=(async()=>{
   try{
    const c=new AbortController();
    const timeout=setTimeout(()=>c.abort(),8000);
    try{
     const d=await api('status',null,c.signal);
     if(d.ready!==true)throw cloudError('unavailable','ИИ пока не готов.');
     limited=d.limited===true;readyAt=Date.now();return true;
    }catch(e){
     if(c.signal.aborted)throw cloudError('unavailable','ИИ не ответил на проверку доступности. Повторите позже.');
     throw e;
    }finally{clearTimeout(timeout)}
   }catch(e){readyAt=0;throw e}
   finally{statusRequest=null}
  })();
  return statusRequest;
 }
 // Cancel the consumer immediately, without cancelling a shared readiness
 // request which may also be used by an explicit connection check.
 function awaitReady(signal){
  if(signal.aborted)return Promise.reject(Error('Запрос отменён.'));
  return new Promise((resolve,reject)=>{
   const abort=()=>{signal.removeEventListener('abort',abort);reject(Error('Запрос отменён.'))};
   signal.addEventListener('abort',abort,{once:true});
   status(false).then(value=>{signal.removeEventListener('abort',abort);resolve(value)},error=>{signal.removeEventListener('abort',abort);reject(error)});
  });
 }
 function checkSlides(d,count){
  if(!Array.isArray(d?.slides)||d.slides.length!==count)throw cloudError('output','Сервер не завершил все слайды.');
  const headings=new Set(),bodies=new Set();
  for(let i=0;i<d.slides.length;i++){
   const s=d.slides[i];
   if(!s||typeof s.heading!=='string'||!s.heading.trim()||s.heading.length>180||typeof s.body!=='string'||s.body.length>1500||(i>0&&!s.body.trim()))throw cloudError('output','Сервер вернул незаполненный слайд.');
   const h=s.heading.trim().toLocaleLowerCase('ru'),b=s.body.trim().toLocaleLowerCase('ru').replace(/\s+/gu,' ');
   if(headings.has(h)||i>0&&bodies.has(b))throw cloudError('output','Сервер вернул повторяющиеся слайды.');
   headings.add(h);if(i>0)bodies.add(b);
  }
  return d.slides;
 }
 // Diagnostics are optional and cannot be allowed to break an otherwise
 // valid deck. Project only known bounded fields used by the editor.
 function checkedReport(raw,count){
  if(!raw||typeof raw!=='object'||Array.isArray(raw))return null;
  const out={},object=v=>v&&typeof v==='object'&&!Array.isArray(v);
  const terms=v=>Array.isArray(v)&&v.length<=12&&v.every(t=>typeof t==='string'&&t.trim()&&t.length<=80);
  const ids=v=>Array.isArray(v)&&v.length<=count&&v.every(i=>Number.isInteger(i)&&i>=1&&i<=count)&&new Set(v).size===v.length;
  const t=raw.term_coverage;
  if(object(t)&&['visible','notes_only','absent'].every(k=>terms(t[k]))){
   const all=[...t.visible,...t.notes_only,...t.absent];
   if(all.length<=12&&new Set(all).size===all.length)out.term_coverage={visible:t.visible.slice(),notes_only:t.notes_only.slice(),absent:t.absent.slice()};
  }
  const audit=raw.source_audit,ak=['supported_slides','without_quote','visible_unmatched','notes_unmatched'];
  if(object(audit)&&ak.every(k=>ids(audit[k]))&&new Set([...audit.supported_slides,...audit.without_quote]).size===audit.supported_slides.length+audit.without_quote.length)
   out.source_audit=Object.fromEntries(ak.map(k=>[k,audit[k].slice()]));
  const defects=raw.content_defects,dk=['filler_rows','duplicate_rows','repeated_theses','similar_theses','title_only','markup'];
  if(object(defects)&&dk.every(k=>ids(defects[k])))out.content_defects=Object.fromEntries(dk.map(k=>[k,defects[k].slice()]));
  if(ids(raw.literal_cleanup))out.literal_cleanup=raw.literal_cleanup.slice();
  for(const key of ['generic_headings','long_body'])if(ids(raw[key]))out[key]=raw[key].slice();
  if(['improved','unchanged','rejected','quota_exhausted','not_completed','not_needed','public_limit'].includes(raw.review_status))out.review_status=raw.review_status;
  return Object.keys(out).length?out:null;
 }
 function checkedBatch(result,targets){
  const fail=()=>{throw cloudError('output','Некорректный список правок.')};
  if(!Array.isArray(targets)||!targets.length||targets.length>4||!Array.isArray(result?.revisions)||result.revisions.length!==targets.length)fail();
  const expected=new Map(targets.map(t=>[t.id,t.limit])),got=new Map();
  if(expected.size!==targets.length)fail();
  for(const item of result.revisions){
   if(!item||!expected.has(item.id)||got.has(item.id)||typeof item.text!=='string'||!item.text.trim()||item.text.length>expected.get(item.id))fail();
   got.set(item.id,{id:item.id,text:item.text});
  }
  return targets.map(t=>got.get(t.id));
 }
 // Mirror the public generation contract before sending any material.
 // Reject rather than silently truncating the user's source or requirements.
 function generationPayload(r){
  const check=(v,max,label,required=false)=>{
   if(typeof v!=='string')throw cloudError('request',label+': нужен текст.');
   if(v.length>max)throw cloudError('request',label+': максимум '+max+' символов. Сейчас '+v.length+'.');
   if(required&&!v.trim())throw cloudError('request','Введите тему презентации.');
   return v.trim();
  };
  if(![5,10,15,20].includes(r?.count))throw cloudError('request','Выберите 5, 10, 15 или 20 слайдов.');
  const out={topic:check(r.topic,180,'Тема',true),count:r.count,material:check(r.material??'',20000,'Исходный материал'),audience:check(r.audience??'',160,'Аудитория'),task:check(r.task??'',1200,'Пожелания'),required_terms:check(r.required_terms??'',600,'Обязательные понятия'),genre:check(r.genre??'auto',30,'Жанр')};
  if(!['auto','overview','learning','story','creative','tutorial','product','report','research'].includes(out.genre))throw cloudError('request','Выберите допустимый жанр презентации.');
  const terms=[...new Set(out.required_terms.split(/\r?\n/u).map(t=>t.trim()).filter(Boolean))];
  if(terms.length>12||terms.some(t=>t.length>80||!/\p{L}|\p{N}/u.test(t)))throw cloudError('request','Укажите не более 12 обязательных понятий, каждое до 80 символов, по одному на строке.');
  return out;
 }
 async function generate(r,progress=()=>{},active=()=>true){
  if(!enabled)throw Error('Серверный режим ещё не подключён.');
  if(controller)throw Error('Запрос уже выполняется.');
  const payload=generationPayload(r);
  const c=new AbortController();controller=c;
  const timer=setTimeout(()=>c.abort(),570000);
  try{
   progress('Проверяем доступность ИИ…');
   checkCooldown();await awaitReady(c.signal);if(!active()||c.signal.aborted)throw Error('Создание отменено.');
   progress(limited?'ИИ создаёт презентацию в ограниченном облачном режиме. Можно отменить запрос.':'ИИ создаёт презентацию. Можно отменить запрос.');
   // Allowlisted fields only: no project history, settings, or model selection.
   const data=await api('generate',payload,c.signal);
   if(!active()||c.signal.aborted)throw Error('Создание отменено.');
   return {slides:checkSlides(data,r.count),warning:'Презентация создана с ИИ. Проверьте факты и источники.',report:checkedReport(data.report,r.count)};
  }catch(e){if(!c.signal.aborted&&readinessInvalidated(e))readyAt=0;if(c.signal.aborted)throw cloudError('cancelled','Запрос остановлен или превышено время ожидания.');throw e}
  finally{clearTimeout(timer);if(controller===c)controller=null}
 }
 async function revise(r,signal,batch=false){
  if(!enabled)throw Error('Серверный режим ещё не подключён.');
  if(controller)throw Error('Запрос уже выполняется.');
  if(signal?.aborted)throw Error('Правка отменена.');
  const c=new AbortController();controller=c;
  const abort=()=>c.abort();
  signal?.addEventListener('abort',abort,{once:true});
  const timer=setTimeout(abort,220000);
  try{
   checkCooldown();await awaitReady(c.signal);if(c.signal.aborted)throw Error('Правка отменена.');
   const result=await api(batch?'revise-batch':'revise-text',batch?{instruction:r.instruction,targets:r.targets.map(t=>({id:t.id,original:t.original,limit:t.limit}))}:{original:r.original,instruction:r.instruction,limit:r.limit},c.signal);
   if(c.signal.aborted)throw Error('Правка отменена.');
   if(batch)return {revisions:checkedBatch(result,r.targets)};
   if(typeof result?.text!=='string'||!result.text.trim()||result.text.length>r.limit)throw Error('Некорректный текст модели.');
   return {text:result.text,limitations:'Проверьте факты и смысл предложенной правки.'};
  }catch(e){if(!c.signal.aborted&&readinessInvalidated(e))readyAt=0;if(c.signal.aborted)throw cloudError('cancelled','Правка отменена или превышено время ожидания.');throw e}
  finally{clearTimeout(timer);signal?.removeEventListener('abort',abort);if(controller===c)controller=null}
 }
 async function chat(r,signal){
  if(!enabled)throw Error('Серверный режим ещё не подключён.');
  if(controller||signal?.aborted)throw Error('Запрос уже выполняется или отменён.');
  const c=new AbortController();controller=c;
  const abort=()=>c.abort();signal?.addEventListener('abort',abort,{once:true});
  const timer=setTimeout(abort,220000);
  try{
   checkCooldown();await awaitReady(c.signal);if(c.signal.aborted)throw Error('Диалог отменён.');
   const result=await api('chat',{question:r.question,context:r.context,history:r.history.map(t=>({question:t.question,answer:t.answer}))},c.signal);
   if(c.signal.aborted||typeof result?.answer!=='string'||!result.answer.trim()||result.answer.length>2500)throw Error('Ответ не завершён.');
   return {answer:result.answer};
  }catch(e){if(!c.signal.aborted&&readinessInvalidated(e))readyAt=0;if(c.signal.aborted)throw cloudError('cancelled','Диалог отменён или превышено время ожидания.');throw e}
  finally{clearTimeout(timer);signal?.removeEventListener('abort',abort);if(controller===c)controller=null}
 }
 window.PresentationHostedAI={enabled,requiresAccess,hasAccess,setAccess,status,retrySeconds,isLimited:()=>limited,generate,revise,chat,reviseBatch:(r,signal)=>revise(r,signal,true),checkSlides,cancel:()=>controller?.abort()};
})();
