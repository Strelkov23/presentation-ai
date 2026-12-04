"""Server and client contracts: no client model choice, no empty/duplicate slide."""
import sys
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import hosted_gateway as h
request={'topic':'Госплан','count':5}
p=h.payload(request,'operator-model')
assert p['model']=='operator-model' and p['mode']=='refine'
for bad in [{**request,'model':'user-model'},{**request,'count':True},{**request,'material':'x'*20001},{**request,'topic':''}]:
    try: h.payload(bad,'operator-model')
    except ValueError: pass
    else: raise AssertionError(bad)
slides=[{'heading':f'Тема {i}','body':f'Тезис {i}' if i else ''} for i in range(5)]
assert len(h.checked_result({'slides':slides},5)['slides'])==5
for bad in [slides[:3], [*slides[:4],slides[3]], [*slides[:4],{'heading':'Последний','body':''}]]:
    try: h.checked_result({'slides':bad},5)
    except ValueError: pass
    else: raise AssertionError(bad)
script=r"""
global.window=globalThis;
global.location={protocol:'https:'};
global.PRESENTATION_HOSTED_CONFIG={enabled:true};
const assert=require('node:assert/strict');
require('./hostedai.js');
const slides=Array.from({length:5},(_,i)=>({heading:'Тема '+i,body:i?'Тезис '+i:''}));
let calls=[];
global.fetch=async(path,opts)=>{calls.push({path,opts});return {ok:true,json:async()=>path.endsWith('status')?{ready:true}:{slides}}};
(async()=>{
for(const [bad,message] of [
 [{topic:'',count:5},/Введите тему/],
 [{topic:'Тема',count:7},/Выберите 5/],
 [{topic:'Тема',count:5,material:'x'.repeat(20001)},/Исходный материал: максимум 20000/],
 [{topic:'Тема',count:5,task:'x'.repeat(1201)},/Пожелания: максимум 1200/],
 [{topic:'Тема',count:5,required_terms:Array.from({length:13},(_,i)=>'Термин '+i).join('\n')},/12 обязательных понятий/],
 [{topic:'Тема',count:5,genre:'unknown'},/жанр/]
]){
 await assert.rejects(PresentationHostedAI.generate(bad),e=>e.code==='request'&&message.test(e.message));
 assert.equal(calls.length,0);
}
const r=await PresentationHostedAI.generate({topic:'Госплан',count:5,model:'ignored',project:'private'});
assert.equal(r.slides.length,5);
assert.equal(calls.length,2);
assert.equal(calls[1].path,'/api/public/generate');
const body=JSON.parse(calls[1].opts.body);
assert.ok(!('model' in body)&&!('project' in body));
assert.throws(()=>PresentationHostedAI.checkSlides({slides:slides.slice(1)},5));
await PresentationHostedAI.generate({topic:'Повторный запрос',count:5});
assert.equal(calls.length,3);assert.equal(calls[2].path,'/api/public/generate');
await PresentationHostedAI.status();assert.equal(calls.length,4);
console.log('PASS: server-only generation contract, no downloaded model or project payload');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
