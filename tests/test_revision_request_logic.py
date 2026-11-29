"""Exercise the actual AI revision request handlers with simulated asynchronous API."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
src=(root/'ai.js').read_text(encoding='utf-8')
code=src[src.index('let revisionState=null'):src.index('\nmode();',src.index('let revisionState=null'))]
setup=r"""
const assert=require('node:assert/strict');
const fields=new Map();
const ui=id=>{if(!fields.has(id))fields.set(id,{value:'',disabled:false,textContent:'',replaceChildren(){},click(){this.onclick?.()}});return fields.get(id)};
const local=true,reviseOpen={},reviseDialog={open:true,addEventListener(){}};
const E=()=>({style:{},append(){}});
let project={slides:[{body:'Исходный текст'}]},selected=0;
const revisedSlide=(s,t,v)=>v.trim()&&v.length<=t.limit?{...s,body:v}:null;
let queue=[],calls=[];
function request(path,opts){calls.push(opts?JSON.parse(opts.body):{path});return new Promise(resolve=>queue.push(resolve))}
const Option=function(label,value){this.label=label;this.value=value};
"""
checks=r"""
(async()=>{
 const target={original:'Исходный текст',limit:500};
 const init=()=>{reviseDialog.open=true;revisionState={snapshot:JSON.stringify(project),index:selected,slide:project.slides[0],target};ui('reviseField').value='body';ui('reviseModel').value='model';ui('reviseInstruction').value='Уточни';ui('reviseNew').value='Ручная правка';refreshRevisionRun()};
 ui('revisePreview').onclick=()=>revStatus('Предпросмотр');
 init();
 let pending=ui('reviseRun').onclick();
 assert.equal(calls[0].original,'Ручная правка');
 assert(ui('reviseRun').disabled);
 ui('reviseInstruction').value='Другая задача';
 queue.shift()({text:'Старый ответ'});await pending;
 assert.equal(ui('reviseNew').value,'Ручная правка');
 assert(!ui('reviseRun').disabled);
 assert(ui('reviseStatus').textContent.includes('не применён'));
 init();
 pending=ui('reviseRun').onclick();
 revisionSerial++;init();
 assert(ui('reviseRun').disabled);
 await ui('reviseRun').onclick();
 assert.equal(calls.length,2);
 queue.shift()({text:'Ответ старого диалога'});await pending;
 assert.equal(ui('reviseNew').value,'Ручная правка');
 assert(!ui('reviseRun').disabled);
 pending=ui('reviseRun').onclick();
 queue.shift()({text:'Готовая правка',limitations:'Проверены числа'});await pending;
 assert.equal(ui('reviseNew').value,'Готовая правка');
 assert(ui('reviseStatus').textContent.includes('Предпросмотр'));
 assert(ui('reviseStatus').textContent.includes('Проверены числа'));
 init();pending=ui('reviseRun').onclick();
 project={slides:[{body:'Новый проект'}]};
 queue.shift()({text:'Чужой ответ'});await pending;
 assert.equal(ui('reviseNew').value,'Ручная правка');
 assert(ui('reviseStatus').textContent.includes('не применён'));
 init();
 let discovery=ui('reviseModels').onclick();
 assert(ui('reviseRun').disabled);
 assert(ui('reviseModels').disabled);
 const discoveryCount=calls.length;
 await ui('reviseRun').onclick();await ui('reviseModels').onclick();
 assert.equal(calls.length,discoveryCount);
 queue.shift()({models:['model','other']});await discovery;
 assert(!ui('reviseRun').disabled);
 assert(!ui('reviseModels').disabled);
 assert.equal(ui('reviseModel').value,'model');
 pending=ui('reviseRun').onclick();
 const revisionCount=calls.length;
 await ui('reviseModels').onclick();
 assert.equal(calls.length,revisionCount);
 queue.shift()({text:'Результат'});await pending;
 assert(!ui('reviseModels').disabled);
 init();ui('reviseNew').value='';refreshRevisionRun();assert(ui('reviseRun').disabled);
 console.log('PASS: asynchronous revision request lifecycle');
})().catch(e=>{console.error(e);process.exitCode=1});
"""
subprocess.run(['node','-e',setup+code+checks],check=True)

# Exercise the actual transport separately from the mocked UI handlers.
transport=src[src.index('async function request(path, options={})'):src.index('function modelNames(')]
transport_checks=r"""
(async()=>{
 const external=new AbortController();
 external.abort();
 let calls=0;
 global.fetch=async()=>{calls++;throw Error('Unexpected fetch')};
 await assert.rejects(request('/api/revise-text',{method:'POST',signal:external.signal}),/отменён/);
 assert.equal(calls,0);
 const running=new AbortController();
 global.fetch=async(path,opts)=>{
  calls++;
  assert.equal(path,'/api/revise-text');
  return new Promise((resolve,reject)=>opts.signal.addEventListener('abort',()=>reject(Error('aborted')),{once:true}));
 };
 const pending=request('/api/revise-text',{method:'POST',signal:running.signal});
 running.abort();
 await assert.rejects(pending,/отменён/);
 assert.equal(calls,1);
 const duringBody=new AbortController();
 global.fetch=async()=>({ok:true,json:async()=>{duringBody.abort();return {text:'Stale'}}});
 await assert.rejects(request('/api/revise-batch',{method:'POST',signal:duringBody.signal}),/отменён/);
 global.fetch=async()=>({ok:true,json:async()=>({text:'Готово'})});
 assert.deepEqual(await request('/api/revise-text',{method:'POST'}),{text:'Готово'});
 console.log('PASS: transport cancellation before fetch, during fetch and JSON parsing');
})().catch(e=>{console.error(e);process.exitCode=1});
"""
subprocess.run(['node','-e',"const assert=require('node:assert/strict');const local=true;\n"+transport+transport_checks],check=True)
