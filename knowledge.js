'use strict';
(()=>{
const by=id=>document.getElementById(id), local=location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname), status=by('kbStatus');
if(!status)return;
let busy=false,results=[],chosen=new Set(),syncBrowserStorage=()=>{};
const controls=['kbAdd','kbList','kbTopic','kbSearch','kbIndex','kbScope'];
const scopeIds=()=>[...by('kbScope').selectedOptions].map(o=>o.value).filter(Boolean).sort();
const scopeRequest=()=>{const ids=scopeIds();return ids.length?{doc_ids:ids}:{}};
const msg=t=>status.textContent=t;
const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n};
// Browser-only collection. Optional local persistence of extracted text,
// never automatic upload. Rebuild fragments from validated stored originals.
function createBrowserKnowledge(storage=null){
 const STORAGE='presentation-ai-document-library-v1',MAX_STORAGE=1500000;
 let remembered=false,stored=null,conflict=false,storageError='';
 const docs=new Map(),MAX_DOCS=30,MAX_CHARS=600000,MAX_EXCERPT=20000;
 let serial=0;
 const tokens=value=>[...new Set(String(value||'').toLocaleLowerCase('ru').replace(/ё/g,'е').match(/[\p{L}\p{N}]+/gu)||[])].filter(w=>w.length>=3);
 function fragments(value){
  const out=[];let location='',rows=[],length=0;
  const flush=()=>{if(rows.length){out.push({position:out.length+1,location,body:rows.join('\n')});rows=[];length=0}};
  for(const raw of value.split(/\r?\n/u)){
   const row=raw.trim();if(!row){flush();continue}
   if(/^\[Пропуск:\s+[^\]\r\n]+\]$/u.test(row)){flush();continue}
   if(/^\[(?:Источник|Страница|Лист)\s*:?\s+[^\]\r\n]+\]$/u.test(row)){flush();location=row.slice(0,120);continue}
   // Keep complete table rows and sentences whenever possible. A long
   // unbroken line is cut at a whitespace boundary, without inventing text.
   let rest=row;
   while(rest){
    let cut=Math.min(rest.length,900);
    if(cut<rest.length){const boundary=rest.lastIndexOf(' ',cut);if(boundary>450)cut=boundary;else if(/[\uD800-\uDBFF]/u.test(rest[cut-1]))cut--}
    const part=rest.slice(0,cut).trim();rest=rest.slice(cut).trimStart();
    if(length+part.length+(rows.length?1:0)>900)flush();
    if(part){rows.push(part);length+=part.length+(rows.length>1?1:0)}
    if(rest)flush();
   }
  }
  flush();return out;
 }
 const meta=d=>({id:d.id,name:d.name,characters:d.text.length,truncated:d.truncated,warnings:[...d.warnings]});
 function decode(raw){
  if(typeof raw!=='string'||raw.length>MAX_STORAGE)throw Error('Размер сохранённой базы превышен.');
  const saved=JSON.parse(raw);
  if(saved?.version!==1||!Array.isArray(saved.documents)||saved.documents.length>MAX_DOCS||
     !Number.isSafeInteger(saved.serial)||saved.serial<0||saved.serial>1000000000)throw Error('Некорректная база документов.');
  const next=new Map(),texts=new Set();let total=0;
  for(const d of saved.documents){
   if(!d||typeof d.id!=='string'||!/^web-[a-z0-9]{1,8}$/.test(d.id)||next.has(d.id)||
      parseInt(d.id.slice(4),36)>saved.serial||parseInt(d.id.slice(4),36)<1||
      typeof d.name!=='string'||!d.name.trim()||d.name.length>180||/[\r\n\[\]]/.test(d.name)||
      typeof d.text!=='string'||!d.text.trim()||d.text.includes('\0')||d.text.length>MAX_EXCERPT||texts.has(d.text)||
      typeof d.truncated!=='boolean'||!Array.isArray(d.warnings)||d.warnings.length>20||
      d.warnings.some(w=>typeof w!=='string'||w.length>300))throw Error('Некорректная запись базы.');
   total+=d.text.length;if(total>MAX_CHARS)throw Error('Лимит базы превышен.');
   const parts=fragments(d.text);if(!parts.length)throw Error('Пустой документ.');
   texts.add(d.text);next.set(d.id,{id:d.id,name:d.name,text:d.text,truncated:d.truncated,warnings:[...d.warnings],parts});
  }
  return {next,serial:saved.serial};
 }
 function replaceDocs(next){docs.clear();for(const [id,d] of next)docs.set(id,d)}
 function load(){
  if(!storage)return;
  try{
   stored=storage.getItem(STORAGE);
   if(stored===null)return;
   const loaded=decode(stored);replaceDocs(loaded.next);serial=loaded.serial;remembered=true;
  }catch{conflict=true;storageError='Сохранённая база повреждена или недоступна. Очистите её перед новым сохранением.'}
 }
 function checkStorage(){
  if(!remembered)return;
  try{if(storage.getItem(STORAGE)===stored)return}catch{}
  remembered=false;conflict=true;replaceDocs(new Map());
  storageError='База изменилась в другой вкладке. Откройте страницу заново.';
  throw Error(storageError);
 }
 function write(next,nextSerial){
  if(!storage||conflict)throw Error('Хранение недоступно. Проверьте состояние базы.');
  if(storage.getItem(STORAGE)!==stored)throw Error('База изменилась в другой вкладке.');
  const raw=JSON.stringify({version:1,serial:nextSerial,documents:[...next.values()].map(({parts,...d})=>d)});
  if(raw.length>MAX_STORAGE)throw Error('Размер сохранённой базы превышен.');
  // Write before modifying memory: a failed quota write preserves the old state.
  storage.setItem(STORAGE,raw);stored=raw;
 }
 function commit(next,nextSerial=serial){
  checkStorage();if(remembered)write(next,nextSerial);
  replaceDocs(next);serial=nextSerial;
 }
 function setRemember(value){
  checkStorage();
  if(value===remembered)return true;
  if(value){write(docs,serial);remembered=true;storageError='';return true}
  storage.removeItem(STORAGE);stored=null;remembered=false;storageError='';return true;
 }
 function eraseAll(){
  // Explicit destructive action; remove even an invalid stored snapshot.
  if(storage)storage.removeItem(STORAGE);
  replaceDocs(new Map());serial=0;remembered=false;stored=null;conflict=false;storageError='';
 }
 function state(){return {remembered,conflict,error:storageError,available:!!storage}}
 function externalChange(){try{checkStorage()}catch{}return state()}
 load();
 function add(name,value,warnings=[]){
  checkStorage();
  if(typeof name!=='string'||!name.trim()||typeof value!=='string'||!value.trim()||value.includes('\0'))throw Error('Нет читаемого текста.');
  const clean=value.slice(0,MAX_EXCERPT),safeName=name.replace(/[\r\n\[\]]/g,'_').slice(0,180);
  for(const d of docs.values())if(d.text===clean)return {...meta(d),duplicate:true};
  if(docs.size>=MAX_DOCS||[...docs.values()].reduce((n,d)=>n+d.text.length,0)+clean.length>MAX_CHARS)throw Error('Лимит базы: 30 документов и 600 000 символов. Удалите ненужные материалы.');
  const parts=fragments(clean);if(!parts.length)throw Error('Не найдены текстовые фрагменты.');
  const notices=Array.isArray(warnings)?warnings.filter(w=>typeof w==='string').slice(0,20).map(w=>w.slice(0,300)):[];
  const d={id:'web-'+(serial+1).toString(36),name:safeName,text:clean,parts,warnings:notices,truncated:value.length>MAX_EXCERPT||notices.some(w=>/огранич|сокращ|лимит/iu.test(w))};
  const next=new Map(docs);next.set(d.id,d);commit(next,serial+1);return {...meta(d),duplicate:false};
 }
 // Lexical ranking, not semantic retrieval. Cache only derived token lists
 // in memory; rebuilt fragments and validated originals remain authoritative.
 const indexCache=new WeakMap();
 const stopWords=new Set('что как для это этот эта эти того том при над под или где когда который которая которые какие какой какая можно нужно нужно ли если чем чего есть быть были была будет между через также about with from this that what which when where how the and for are was were'.split(' '));
 const sequence=value=>(String(value||'').toLocaleLowerCase('ru').replace(/ё/g,'е').match(/[\p{L}\p{N}]+/gu)||[]);
 const queryWords=value=>{
  const all=tokens(value),useful=all.filter(w=>!stopWords.has(w));return (useful.length?useful:all).slice(0,24);
 };
 function indexed(p){
  let entry=indexCache.get(p);
  if(!entry){
   const seq=sequence(p.body),bag=new Map(),prefixes=new Set();
   seq.forEach((v,i)=>{if(v.length<3)return;if(!bag.has(v))bag.set(v,[]);bag.get(v).push(i);if(v.length>=6)prefixes.add(v.slice(0,5))});
   entry={seq,bag,prefixes};indexCache.set(p,entry);
  }
  return entry;
 }
 function search({query,expanded=false,doc_ids}={}){
  checkStorage();
  if(typeof query!=='string'||query.length>500)throw Error('Введите поисковые слова (до 500 символов).');
  const words=queryWords(query),phrase=sequence(query).slice(0,24);
  if(!words.length)throw Error('Введите поисковые слова длиной от трёх символов.');
  if(doc_ids!==undefined&&(!Array.isArray(doc_ids)||doc_ids.length>MAX_DOCS))throw Error('Некорректная область поиска.');
  const scope=doc_ids===undefined?null:new Set(doc_ids);
  if(scope&&[...scope].some(id=>!docs.has(id)))throw Error('Выбранный документ недоступен. Обновите список.');
  const entries=[];
  for(const d of docs.values()){
   if(scope&&!scope.has(d.id))continue;
   for(const p of d.parts)entries.push({d,p,index:indexed(p)});
  }
  // Fragment document frequency is calculated within the selected scope.
  const df=new Map(words.map(w=>[w,0]));
  for(const {index} of entries)for(const w of words)if(index.bag.has(w))df.set(w,df.get(w)+1);
  const weight=w=>1+Math.log(1+(entries.length-df.get(w)+.5)/(df.get(w)+.5));
  const hits=[];
  for(const {d,p,index} of entries){
   let exact=0,approx=0,score=0;
   const positions=[];
   for(const w of words){
    const matches=index.bag.get(w);
    if(matches){
     exact++;score+=weight(w)*(3+Math.min(2,matches.length-1)*.25);
     for(const pos of matches)positions.push({pos,w});
    }else if(expanded&&w.length>=6&&index.prefixes.has(w.slice(0,5))){
     approx++;score+=.65;
    }
   }
   if(!exact&&!approx)continue;
   // Reward proximity between DISTINCT exact terms, not repeated words.
   positions.sort((a,b)=>a.pos-b.pos);
   let distance=Infinity;
   for(let i=1;i<positions.length;i++)if(positions[i].w!==positions[i-1].w)distance=Math.min(distance,positions[i].pos-positions[i-1].pos);
   if(distance<=8)score+=2/distance;
   if(words.length>1&&words.every(w=>index.bag.has(w)))score+=2;
   // Exact phrase bonus uses the original query sequence, including stopwords.
   if(phrase.length>=2&&phrase.length<=8&&index.seq.some((_,i)=>phrase.every((w,j)=>index.seq[i+j]===w)))score+=3;
   hits.push({doc_id:d.id,name:d.name,...p,matched_terms:exact+approx,total_terms:words.length,exact_terms:exact,score});
  }
  return hits.sort((a,b)=>b.score-a.score||b.exact_terms-a.exact_terms||b.matched_terms-a.matched_terms||a.doc_id.localeCompare(b.doc_id)||a.position-b.position).slice(0,24);
 }
 // Build a bounded context from ranked excerpts. Prefer diverse documents
 // among matching results, without replacing existing user material.
 function context({query,material='',expanded=false,doc_ids,slide_count=5}={}){
  if(typeof material!=='string'||material.length>20000)throw Error('Материал превышает 20 000 символов.');
  const hits=search({query,expanded,doc_ids}),limit=Math.min(10,Math.max(3,Number.isInteger(slide_count)?Math.ceil(slide_count/2):3));
  const distinct=new Set(),first=[],rest=[];
  for(const hit of hits){if(distinct.has(hit.doc_id))rest.push(hit);else{distinct.add(hit.doc_id);first.push(hit)}}
  const sources=[],seen=new Set();let next=material,duplicates=0;
  for(const hit of [...first,...rest]){
   if(sources.length>=limit)break;
   const key=hit.body.trim().replace(/\s+/gu,' ');
   if(seen.has(key)||next.includes(hit.body)){duplicates++;continue}
   const plan=planSourceInsertion(next,[hit],new Set([0]));
   if(!plan.added){duplicates+=plan.duplicate;continue}
   next=plan.material;seen.add(key);sources.push(hit);
  }
  return {material:next,sources,found:hits.length,duplicate_fragments:duplicates,characters:next.length};
 }
 // Local chat search returns exact excerpts only. It never fabricates an
 // answer or sends document contents to an inference provider.
 function excerpts({query,doc_ids}={}){
  if(!Array.isArray(doc_ids)||!doc_ids.length)throw Error('Выберите документы для поиска.');
  const words=queryWords(query),hits=search({query,expanded:true,doc_ids}),out=[],seen=new Set();
  for(const hit of hits){
   if(out.length>=4)break;
   const body=hit.body;let best='';
   const segments=body.split(/\n/u).flatMap(row=>row.includes('|')||/\d[.,]\d|[а-яa-z]\.\s*[а-яa-z]\./iu.test(row)?[row]:row.match(/[^.!?…]+(?:[.!?…]+(?=\s|$)|$)/gu)||[row]);
   let score=-1;
   for(const segment of segments){
    const q=segment.trim();if(q.length<12||q.length>180)continue;
    const bag=tokens(q),n=words.filter(w=>bag.some(v=>v===w||w.length>=6&&v.slice(0,5)===w.slice(0,5))).length;
    if(n>score){best=q;score=n}
   }
   if(!best||score===0){
    const matches=[...body.matchAll(/[\p{L}\p{N}]+/gu)];
    const match=matches.find(m=>{const v=tokens(m[0])[0]||'';return words.some(w=>v===w||w.length>=6&&v.slice(0,5)===w.slice(0,5))});
    let start=Math.max(0,(match?.index||0)-45);
    if(start){const boundary=body.indexOf(' ',start);if(boundary>=start&&boundary<(match?.index||0))start=boundary+1}
    let end=Math.min(body.length,start+180);
    if(end<body.length){const boundary=body.lastIndexOf(' ',end);if(boundary>start+80)end=boundary;else if(/[\uD800-\uDBFF]/u.test(body[end-1]))end--}
    best=body.slice(start,end).trim();
   }
   if(best.length<12||best.length>180||!body.includes(best)||seen.has(best))continue;
   seen.add(best);out.push({id:'K'+(out.length+1),name:hit.name,location:hit.location,position:hit.position,quote:best});
  }
  return out;
 }
 function remove(id){checkStorage();if(!docs.has(id))return false;const next=new Map(docs);next.delete(id);commit(next);return true}
 return {add,list:()=>{checkStorage();return [...docs.values()].map(meta)},search,context,excerpts,remove,setRemember,eraseAll,state,externalChange,storageKey:STORAGE};
}
let documentStorage=null;
if(!local){try{documentStorage=window.localStorage}catch{}}
const browserKnowledge=createBrowserKnowledge(documentStorage);
window.PresentationBrowserKnowledge=browserKnowledge;
async function browserCall(path,payload){
 if(path==='list')return {documents:browserKnowledge.list()};
 if(path==='delete'){browserKnowledge.remove(payload.id);return {ok:true}}
 if(path==='search')return {results:browserKnowledge.search(payload)};
 if(path==='context')return browserKnowledge.context(payload);
 throw Error('Эта функция доступна только в локальном редакторе.');
}
async function call(path,payload){if(!local)return browserCall(path,payload);const r=await fetch('/api/knowledge/'+path,{...(payload===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}),cache:'no-store',signal:AbortSignal.timeout(path.startsWith('semantic/')||payload?.semantic?240000:60000)});const d=await r.json();if(!r.ok)throw Error(d.error||'Ошибка базы знаний');return d}
async function run(fn){if(busy)return;busy=true;controls.forEach(id=>by(id).disabled=true);by('kbApply').disabled=true;syncBrowserStorage();try{await fn()}catch(e){msg(e.message)}finally{busy=false;controls.forEach(id=>by(id).disabled=!local&&id==='kbIndex');syncBrowserStorage();updateSelection()}}
async function list(){const d=await call('list'),root=by('kbDocs'),scope=by('kbScope'),selected=new Set(scopeIds());root.replaceChildren();
 scope.replaceChildren(new Option('Вся база знаний',''));
 for(const {id,label} of sourceOptions(d.documents.map(f=>({doc_id:f.id,name:f.name})))){const opt=new Option(label,id);opt.selected=selected.has(id);scope.append(opt)}
 const missing=[...selected].filter(id=>!d.documents.some(f=>f.id===id));
 for(const id of missing){const opt=new Option('Недоступный документ · '+id.slice(0,10),id);opt.selected=true;scope.append(opt)}
 if(scopeIds().length)scope.options[0].selected=false;else scope.options[0].selected=true;
 if(missing.length)resetResults();for(const f of d.documents){const row=el('div');row.style.cssText='padding:6px;border-bottom:1px solid #aeb8c8';row.append(el('div',`${f.name} · ${f.characters.toLocaleString('ru-RU')} символов${f.truncated?' · часть документа':''}`));if(f.warnings.length)row.append(el('small',f.warnings.join(' ')));const del=el('button','Удалить');del.type='button';del.onclick=()=>{if(!confirm('Удалить документ из базы знаний?'))return;run(async()=>{await call('delete',{id:f.id});resetResults();await list();msg('Документ удалён из базы. Ранее вставленный текст не удаляется.')})};row.append(del);root.append(row)}if(!d.documents.length)root.append(el('p','База пуста.'))}
const b64=file=>new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(String(r.result).split(',')[1]);r.onerror=()=>reject(Error('Не удалось прочитать файл'));r.readAsDataURL(file)});
by('kbList').onclick=()=>run(async()=>{await list();msg('Список документов обновлён.')});
by('kbAdd').onclick=()=>run(async()=>{const files=Array.from(by('docfiles').files||[]);if(!files.length||files.length>10)throw Error('Выберите от 1 до 10 файлов в поле импорта');const logs=[];for(const f of files){try{if(!f.size||f.size>8*1024*1024)throw Error('Допустимый размер — до 8 МБ');let d;
 if(local)d=await call('add',{name:f.name,base64:await b64(f)});
 else{if(!window.PresentationBrowserDocuments)throw Error('Импорт документов недоступен.');const parsed=await window.PresentationBrowserDocuments.extract(f);d=browserKnowledge.add(f.name,parsed.text,parsed.warnings)}logs.push(f.name+': '+(d.duplicate?'уже в базе':`${d.characters} символов добавлено`)+(d.truncated?' (не весь документ)':'')+'\n'+d.warnings.join('\n'))}catch(e){logs.push(f.name+': '+e.message)}msg(logs.join('\n\n'))}await list()});
function sourceOptions(results){
 const docs=new Map();
 for(const f of results)if(!docs.has(f.doc_id))docs.set(f.doc_id,f.name);
 const counts=new Map();
 for(const name of docs.values())counts.set(name,(counts.get(name)||0)+1);
 return [...docs].sort((a,b)=>a[1].localeCompare(b[1],'ru')||a[0].localeCompare(b[0])).map(([id,name])=>({id,label:counts.get(name)>1?name+' · '+id.slice(0,10):name}));
}
function planSourceInsertion(material,results,chosen){
 let next=material,added=0,duplicate=0,overflow=0;
 for(const i of [...chosen].sort((a,b)=>a-b)){
  const f=results[i];if(!f)continue;
  const block='[Источник: '+f.name.replace(/[\r\n\[\]]/g,'_')+']\n'+(f.location?f.location+'\n':'')+f.body,sep=next?'\n\n':'';
  if(next.includes(block)){duplicate++;continue}
  if(next.length+sep.length+block.length>20000){overflow++;continue}
  next+=sep+block;added++;
 }
 return {material:next,added,duplicate,overflow};
}
window.knowledgeInsertionPlan=planSourceInsertion;
function resetResults(){
 results=[];chosen.clear();by('kbResults').replaceChildren();
 by('kbDocumentFilter').replaceChildren(new Option('Все документы',''));
 by('kbResultTools').hidden=true;updateSelection();
}
function updateSelection(){
 const {material:next,added,duplicate,overflow}=planSourceInsertion(by('material').value,results,chosen);
 by('kbSelectionSummary').textContent='Отмечено: '+chosen.size+' · можно добавить: '+added+' · повторы: '+duplicate+' · не помещаются: '+overflow+' · итоговый объём: '+next.length.toLocaleString('ru-RU')+' / 20 000 символов';
 by('kbApply').disabled=busy||!added;
 by('kbClearSelection').disabled=busy||!chosen.size;
 by('kbSelectVisible').disabled=busy||!results.length;
}
function renderResults(){
 const root=by('kbResults'),filter=by('kbDocumentFilter').value;root.replaceChildren();
 for(const [i,f] of results.entries()){
  if(filter&&f.doc_id!==filter)continue;
  const row=el('div');row.style.cssText='padding:8px;border-bottom:1px solid #aeb8c8';
  const label=el('label');label.style.cssText='display:flex;align-items:center;gap:6px';
  const check=el('input');check.type='checkbox';check.checked=chosen.has(i);check.dataset.kbIndex=i;
  check.onchange=()=>{if(check.checked)chosen.add(i);else chosen.delete(i);updateSelection()};
  label.append(check,el('span',f.name+' · '+f.doc_id.slice(0,10)+' '+f.location+' · фрагмент '+f.position+' · совпадений '+f.matched_terms+'/'+f.total_terms+(Number.isInteger(f.exact_terms)?' (точных: '+f.exact_terms+')':'')+(f.semantic_score!=null?' · близость '+f.semantic_score.toFixed(2):'')));
  const text=el('div',f.body);text.style.cssText='white-space:pre-wrap;font-size:12px;max-height:120px;overflow:auto';
  row.append(label,text);root.append(row)
 }
 updateSelection();
}
by('kbDocumentFilter').onchange=renderResults;
by('kbScope').onchange=()=>{if(scopeIds().length)by('kbScope').options[0].selected=false;else by('kbScope').options[0].selected=true;resetResults();msg('Область поиска изменена. Выполните поиск заново.')};
by('kbSelectVisible').onclick=()=>{const filter=by('kbDocumentFilter').value;results.forEach((f,i)=>{if(!filter||f.doc_id===filter)chosen.add(i)});renderResults()};
by('kbClearSelection').onclick=()=>{chosen.clear();renderResults()};
by('material').addEventListener('input',updateSelection);
async function search(){
 resetResults();const query=by('kbQuery').value.trim();
 const expanded=by('kbExpanded').checked,semantic=by('kbSemantic').checked,scope=JSON.stringify(scopeIds());
 const d=await call('search',{query,expanded,semantic,...scopeRequest()});
 if(by('kbQuery').value.trim()!==query||by('kbExpanded').checked!==expanded||by('kbSemantic').checked!==semantic||JSON.stringify(scopeIds())!==scope){msg('Запрос изменился. Повторите поиск.');return}
 results=d.results;
 for(const {id,label} of sourceOptions(results))by('kbDocumentFilter').append(new Option(label,id));
 results.slice(0,5).forEach((_,i)=>chosen.add(i));
 by('kbResultTools').hidden=!results.length;renderResults();
 msg(results.length?'Найдено фрагментов: '+results.length+'. Отметки сохраняются при смене фильтра.':'Совпадений нет. Измените поисковые слова.')
}
let stopIndex=false;
const semanticStatus=by('kbSemanticStatus');
by('kbIndexStop').onclick=()=>{stopIndex=true;by('kbIndexStop').disabled=true;semanticStatus.textContent+=' · остановка после текущего пакета'};
by('kbIndex').onclick=()=>run(async()=>{
 stopIndex=false;by('kbIndexStop').disabled=false;
 try{let d=await call('semantic/status',{});while(true){semanticStatus.textContent=`${d.model}: ${d.indexed} из ${d.total} фрагментов${d.complete?' · индекс готов':''}`;if(d.complete||stopIndex)break;const before=d.indexed;d=await call('semantic/index',{});if(d.indexed<=before&&!d.complete)throw Error('Индексация не продвигается')}
 if(stopIndex&&!d.complete)semanticStatus.textContent+=' · приостановлено, можно продолжить';
 }catch(e){semanticStatus.textContent='Индекс: '+e.message}finally{by('kbIndexStop').disabled=true}
});
if(!local){
 by('kbSemantic').checked=false;by('kbSemantic').disabled=true;by('kbIndex').disabled=true;
 by('kbSemanticStatus').textContent='Поиск учитывает точные фразы, редкие слова и близость терминов. Приближённые словоформы могут давать неточные совпадения. Смысловой индекс доступен только в локальном редакторе.';
 const panel=by('knowledgePanel');panel.querySelector('summary').textContent='Мои документы';
 const intro=panel.querySelector('p');intro.textContent='Добавьте выбранные файлы и найдите нужные выдержки. До 30 документов.';
 const storagePanel=el('div'),label=el('label'),remember=el('input'),erase=el('button','Очистить базу документов'),info=el('p');
 remember.type='checkbox';remember.id='kbRemember';remember.style.width='auto';label.append(remember,document.createTextNode(' Сохранять извлечённый текст в этом браузере'));
 erase.id='kbErase';erase.type='button';info.id='kbStorageStatus';info.className='muted';info.setAttribute('role','status');
 storagePanel.append(label,info,erase);intro.after(storagePanel);
 function syncStorage(){
  const state=browserKnowledge.state();remember.checked=state.remembered;remember.disabled=busy||!state.available||state.conflict;
  erase.disabled=busy;
  info.textContent=state.error||(state.remembered?'Текст сохраняется на этом устройстве без шифрования. Другие пользователи браузера могут получить доступ.':'Текст доступен до закрытия страницы. Сохранение отключено.');
 }
 remember.onchange=()=>{
  if(busy){syncStorage();return}
  if(remember.checked&&!confirm('Сохранять извлечённый текст документов в браузере без шифрования? Не используйте это на общем устройстве.')){syncStorage();return}
  try{browserKnowledge.setRemember(remember.checked);syncStorage()}
  catch(e){syncStorage();msg('Не удалось изменить хранение: '+e.message)}
 };
 erase.onclick=()=>{if(busy||!confirm('Удалить все документы из базы и сохранённую копию? Уже вставленные выдержки и созданные презентации останутся.'))return;
  run(async()=>{browserKnowledge.eraseAll();resetResults();await list();syncStorage();msg('База документов очищена.')});
 };
 window.addEventListener('storage',e=>{
  if(e.key!==browserKnowledge.storageKey&&e.key!==null)return;
  const state=browserKnowledge.externalChange();if(state.conflict){resetResults();list().catch(()=>{});syncStorage();msg(state.error)}
 });
 panel.addEventListener('toggle',()=>{if(panel.open&&!busy){syncStorage();run(list)}});
 syncBrowserStorage=syncStorage;syncStorage();
}
by('kbSearch').onclick=()=>run(search);by('kbTopic').onclick=()=>{by('kbQuery').value=by('topic').value.trim();run(search)};
by('kbApply').onclick=()=>{
 if(busy)return;
 const material=by('material'),plan=planSourceInsertion(material.value,results,chosen);
 material.value=plan.material;material.dispatchEvent(new Event('input',{bubbles:true}));
 msg('Добавлено фрагментов: '+plan.added+'. Повторы: '+plan.duplicate+'. Не помещаются: '+plan.overflow+'. Проверьте материал перед генерацией.')
};
// Explicit opt-in; route both generation buttons through source retrieval without changing the existing generators.
let preparing=false;
const auto=by('kbAuto'), autoStatus=by('kbAutoStatus');
if(!local){auto.disabled=false;autoStatus.textContent='Автоподбор по вашим документам в браузере. Перед использованием покажем выбранные выдержки.';const hint=auto.closest('label')?.nextElementSibling;if(hint)hint.textContent='Для выжимки или ИИ. Существующий текст сохраняется; выбранные выдержки нужно подтвердить.';}
for(const id of ['make','makeai']){
 const button=by(id),original=button.onclick;
 button.onclick=async function(){
  if(!auto.checked)return original.call(button);
  if(preparing||window.creationImagesBusy)return;
  if(by('genmode').value==='rules'){autoStatus.textContent='Для автоподбора выберите краткую выжимку или ИИ.';return}
  const query=resolveTopic(),material=by('material'),before=material.value;
  if(!query){autoStatus.textContent='Введите тему или исходный текст.';return}
  const state=()=>JSON.stringify([by('topic').value,material.value,by('genmode').value,by('genTheme').value,by('genArt').value,by('genRhythm').value,by('genGradient').value,by('count').value,by('audience').value,by('genTask').value,by('genTerms').value,by('genGenre').value,by('aimodel').value,by('creationImages').value,by('creationImageCount').value,by('creationImageDistribution').value,by('creationImageStyle').value,by('creationImageShape').value,by('creationImageComposition').value,by('autoFinish').checked,by('genProof').checked,by('genIcons').checked,auto.checked,by('kbExpanded').checked,by('kbSemantic').checked,scopeIds(),window.PresentationTemplateGeometry?.generationToken?.()||[],project]);
  const snapshot=state();preparing=true;button.disabled=true;autoStatus.textContent='Поиск источников в вашей базе…';
  let proceed=false;
  try{
   const d=await call('context',{query,material:before,expanded:by('kbExpanded').checked,semantic:by('kbSemantic').checked,slide_count:Number(by('count').value),...scopeRequest()});
   if(by('gen').hidden||state()!==snapshot){autoStatus.textContent='Настройки изменились. Повторите создание.';return}
   if(!d.sources.length){
    const reason=d.found?'Новые фрагменты не добавлены: повторы или лимит.':'В базе нет совпадений.';
    autoStatus.textContent=reason;
    if(!before.trim()){autoStatus.textContent+=' Добавьте документы, уточните тему или отключите автоподбор.';return}
    if(!confirm(reason+' Продолжить только с уже введённым материалом?')){autoStatus.textContent+=' Генерация отменена.';return}
    autoStatus.textContent+=' Используется только текущий материал.';
    proceed=true;
   }else{
    const docs=new Set(d.sources.map(f=>f.doc_id));
    const references=d.sources.map(f=>f.name+' · '+f.doc_id.slice(0,10)+(f.location?' · '+f.location:'')+' · фрагмент '+f.position);
    const summary='Подобрано фрагментов: '+d.sources.length+'; документов: '+docs.size+'.'+(d.duplicate_fragments?' Пропущено одинаковых фрагментов: '+d.duplicate_fragments+'.':'')+'\n'+references.join('\n')+'\nИтоговый объём: '+d.characters+' символов.';
    autoStatus.textContent=summary;
    const preview=local?'': '\n\nВыдержки:\n'+d.sources.map(f=>f.name+'\n'+f.body).join('\n\n');
    if(!confirm(summary+preview+'\n\nИспользовать эти источники?')){autoStatus.textContent='Подбор отменён. Материал не изменён.';return}
    material.value=d.material;material.dispatchEvent(new Event('input',{bubbles:true}));
    if(!by('topic').value.trim()){by('topic').value=query;by('topic').dispatchEvent(new Event('input',{bubbles:true}))}
    proceed=true;
   }
  }catch(e){autoStatus.textContent='Подбор не выполнен: '+e.message}
  finally{preparing=false;button.disabled=false}
  if(proceed)return original.call(button);
 };
}
if(!local)msg('Для генерации добавляйте выбранные выдержки в исходный материал. Сохранение базы на устройстве — по желанию.');
})();
