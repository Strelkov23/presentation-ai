'use strict';
(()=>{
const by=id=>document.getElementById(id), input=by('docfiles'), material=by('material'), report=by('docreport'), count=by('doccount');
if(!input||!material)return;
const limit=20000,maxBytes=8*1024*1024,local=location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname);
let busy=false;
const update=()=>count.textContent=`Материал: ${material.value.length.toLocaleString('ru-RU')} / 20 000 символов. Файлы читаются при импорте; в облачном режиме извлечённый текст отправляется только после подтверждения генерации.`;
material.addEventListener('input',update);update();
const base64=async file=>new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result).split(',')[1]);reader.onerror=()=>reject(Error('Не удалось прочитать файл'));reader.readAsDataURL(file)});
async function read(file){
 if(!file.size||file.size>maxBytes)throw Error('Размер файла должен быть от 1 байта до 8 МБ');
 if(!local){
   if(!window.PresentationBrowserDocuments){
    if(!/\.(txt|md)$/i.test(file.name))throw Error('Модуль импорта не загружен.');
    const text=new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer());
    if(!text.trim()||text.includes('\0'))throw Error('Требуется читаемый текст UTF-8');
    return {text:text.slice(0,limit),warnings:text.length>limit?['Выдержка ограничена 20 000 символами.']:[]};
   }
   return window.PresentationBrowserDocuments.extract(file);
 }
 const r=await fetch('/api/extract',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:file.name,base64:await base64(file)}),signal:AbortSignal.timeout(60000)});
 const d=await r.json();if(!r.ok)throw Error(d.error||'Ошибка импорта');return d;
}
// Split the shared character budget fairly among readable documents, with
// unused capacity from short files redistributed to longer ones. Existing
// manually entered material remains untouched in append mode.
function allocateDocumentMaterial(original,entries,cap=20000){
 let remaining=Math.max(0,cap-original.length),hasText=!!original;
 const accepted=[],omitted=[];
 for(const entry of entries){
  const prefix=(hasText?'\n\n':'')+'[Источник: '+entry.name.replace(/[\r\n\[\]]/g,'_')+']\n';
  if(!entry.text.trim()||remaining<prefix.length+1){omitted.push(entry);continue}
  remaining-=prefix.length+1;accepted.push({entry,prefix,budget:1});hasText=true;
 }
 // Water filling: no file monopolizes the common budget.
 let active=accepted.filter(v=>v.entry.text.length>v.budget);
 while(remaining>0&&active.length){
  const share=Math.max(1,Math.floor(remaining/active.length));
  for(const v of active){
   const add=Math.min(remaining,share,v.entry.text.length-v.budget);
   v.budget+=add;remaining-=add;
  }
  active=active.filter(v=>v.budget<v.entry.text.length);
 }
 let value=original;const included=[];
 for(const v of accepted){
  const raw=v.entry.text;
  const distributed=raw.length>v.budget&&/\.(?:txt|md|docx)$/i.test(v.entry.name)?(typeof window!=='undefined'?window.distributedDocumentExcerpt?.(raw,v.budget):null):null;
  let excerpt=distributed||raw.slice(0,v.budget);
  if(raw.length>v.budget&&!distributed){
   // Never leave an incomplete table row or source marker. For prose use
   // the last available word boundary, avoiding a cut surrogate pair.
   const last=excerpt.lastIndexOf('\n'),line=raw.slice(last+1,raw.indexOf('\n',v.budget)<0?raw.length:raw.indexOf('\n',v.budget));
   if((line.includes('|')||/^\s*\[/u.test(line))&&!/[\r\n]/u.test(raw[v.budget]||''))excerpt=last<0?'':excerpt.slice(0,last);
   else if(!/\s/u.test(raw[v.budget]||'')&&!/\s/u.test(excerpt.at(-1)||'')){
    const boundary=excerpt.search(/\s+\S*$/u);excerpt=boundary>=0?excerpt.slice(0,boundary):'';
   }
   excerpt=excerpt.replace(/[\uD800-\uDBFF]$/u,'').trimEnd();
   // Strip a trailing page/sheet marker with no content.
   excerpt=excerpt.replace(/(?:^|\n)\s*\[(?:Источник|Страница|Лист|Пропуск)[^\]\r\n]*\]\s*$/u,'').trimEnd();
  }
  if(!excerpt.trim()){omitted.push(v.entry);continue}
  const prefix=(value?'\n\n':'')+'[Источник: '+v.entry.name.replace(/[\r\n\[\]]/g,'_')+']\n';
  value+=prefix+excerpt;included.push({entry:v.entry,length:excerpt.length,shortened:excerpt.length<raw.length});
 }
 return {value,included,omitted};
}
window.allocateDocumentMaterial=allocateDocumentMaterial;
async function run(append,create=false){
 if(busy||window.creationImagesBusy)return;const files=Array.from(input.files||[]);if(!files.length){report.textContent='Выберите файлы.';return}if(files.length>10){report.textContent='Не более 10 файлов за одну операцию.';return}
 busy=true;by('docreplace').disabled=by('docappend').disabled=by('doccreate').disabled=true;input.disabled=true;const original=material.value,originalProject=JSON.stringify(project),originalMode=by('genmode').value; let success=0,firstName='',shortened=false;const logs=[],entries=[];report.textContent='Чтение локальных документов…';
 try{
  for(const file of files){
   try{const d=await read(file);if(typeof d.text!=='string'||!d.text.trim())throw Error('Нет читаемого текста');entries.push({name:file.name,text:d.text,warnings:Array.isArray(d.warnings)?d.warnings:[]});}
   catch(e){logs.push(file.name+': '+e.message)}
  }
  if(material.value!==original){logs.push('Материал изменился во время импорта: результат не применён.');return}
  const allocation=allocateDocumentMaterial(append?original:'',entries,limit);
  for(const {entry,length,shortened:cut} of allocation.included){
   success++;if(!firstName)firstName=entry.name;
   if(cut||entry.warnings.some(w=>/лимит|сокращ|огранич/i.test(w)))shortened=true;
   logs.push(entry.name+': '+length+' символов.'+(cut?' Выдержка сокращена общим лимитом.':'')+(entry.warnings.length?'\n'+entry.warnings.join('\n'):''));
  }
  for(const entry of allocation.omitted){shortened=true;logs.push(entry.name+': не вошёл — недостаточно места для полного фрагмента.')}
  if(success){material.value=allocation.value;material.dispatchEvent(new Event('input',{bubbles:true}));if(!by('topic').value.trim()){by('topic').value=firstName.replace(/\.[^.]+$/,'').slice(0,180);by('topic').dispatchEvent(new Event('input',{bubbles:true}))}}else logs.push('Исходный материал сохранён без изменений.');
 }finally{report.textContent=logs.join('\n\n');busy=false;input.disabled=by('docreplace').disabled=by('docappend').disabled=by('doccreate').disabled=false;update()}
 if(create&&success===files.length&&!shortened&&!by('gen').hidden&&originalProject===JSON.stringify(project)&&originalMode===by('genmode').value){const isAI=['hosted','browser','ai','refine','pipeline','variants'].includes(by('genmode').value);by(isAI?'makeai':'make').click()}else if(create&&success)report.textContent+='\n\nИмпорт требует проверки (частичный результат, лимит или изменение настроек). Запустите создание вручную.';
}
by('docreplace').onclick=()=>run(false);by('docappend').onclick=()=>run(true);by('doccreate').onclick=()=>run(false,true);
})();
