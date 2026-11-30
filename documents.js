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
async function run(append,create=false){
 if(busy||window.creationImagesBusy)return;const files=Array.from(input.files||[]);if(!files.length){report.textContent='Выберите файлы.';return}if(files.length>10){report.textContent='Не более 10 файлов за одну операцию.';return}
 busy=true;by('docreplace').disabled=by('docappend').disabled=by('doccreate').disabled=true;input.disabled=true;const original=material.value,originalProject=JSON.stringify(project),originalMode=by('genmode').value; let next=append?original:'',success=0,firstName='',shortened=false;const logs=[];report.textContent='Чтение локальных документов…';
 try{
  for(const file of files){
   try{const prefix=(next?'\n\n':'')+'[Источник: '+file.name.replace(/[\r\n\[\]]/g,'_')+']\n';const remaining=limit-next.length-prefix.length;if(remaining<=0){logs.push(file.name+': не вошёл — лимит материала.');continue}const d=await read(file);const excerpt=d.text.slice(0,remaining);if(!excerpt.trim())throw Error('Нет читаемого текста');next+=prefix+excerpt;if(d.text.length>remaining||d.warnings?.some(w=>/лимит|сокращ|огранич/i.test(w)))shortened=true;success++;if(!firstName)firstName=file.name;logs.push(file.name+': '+excerpt.length+' символов.'+(d.text.length>remaining?' Выдержка сокращена общим лимитом.':'')+(d.warnings?.length?'\n'+d.warnings.join('\n'):''));}
   catch(e){logs.push(file.name+': '+e.message)}
  }
  if(material.value!==original){logs.push('Материал изменился во время импорта: результат не применён.');return}
  if(success){material.value=next;material.dispatchEvent(new Event('input',{bubbles:true}));if(!by('topic').value.trim()){by('topic').value=firstName.replace(/\.[^.]+$/,'').slice(0,180);by('topic').dispatchEvent(new Event('input',{bubbles:true}))}}else logs.push('Исходный материал сохранён без изменений.');
 }finally{report.textContent=logs.join('\n\n');busy=false;input.disabled=by('docreplace').disabled=by('docappend').disabled=by('doccreate').disabled=false;update()}
 if(create&&success===files.length&&!shortened&&!by('gen').hidden&&originalProject===JSON.stringify(project)&&originalMode===by('genmode').value){const isAI=['hosted','browser','ai','refine','pipeline','variants'].includes(by('genmode').value);by(isAI?'makeai':'make').click()}else if(create&&success)report.textContent+='\n\nИмпорт требует проверки (частичный результат, лимит или изменение настроек). Запустите создание вручную.';
}
by('docreplace').onclick=()=>run(false);by('docappend').onclick=()=>run(true);by('doccreate').onclick=()=>run(false,true);
})();
