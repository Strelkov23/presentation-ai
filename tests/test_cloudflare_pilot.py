"""Serverless package, strict routes, model projection and global quota with mocked binding."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'deployment'/'cloudflare'))
from package_pilot import package
with tempfile.TemporaryDirectory() as tmp:
    target=package(Path(tmp)/'pilot','https://presentation-ai-pilot.example.workers.dev',3)
    cfg=json.loads((target/'wrangler.json').read_text())
    assert cfg['assets']['run_worker_first'] is True
    assert cfg['vars']['DAILY_CALLS']=='3' and cfg['ai']['binding']=='AI'
    assert cfg['vars']['WORKER_REVISION']==hashlib.sha256((target/'worker.mjs').read_bytes()).hexdigest()
    assert cfg['vars']['PUBLIC_EDITOR_BETA']=='false'
    assert cfg['vars']['PUBLIC_DAILY_CALLS']=='0'
    assert cfg['vars']['EDITOR_PILOT_ENABLED']=='false'
    assert cfg['vars']['EDITOR_ORIGIN']==''
    beta=package(Path(tmp)/'beta','https://presentation-ai-pilot.example.workers.dev',5,True,3)
    v=json.loads((beta/'wrangler.json').read_text())['vars']
    assert v['PUBLIC_EDITOR_BETA']=='true' and v['PUBLIC_DAILY_CALLS']=='3'
    assert v['EDITOR_PILOT_ENABLED']=='true' and v['EDITOR_ORIGIN']=='https://strelkov23.github.io'
    for limit in (-1,5,21,True):
        try:
            package(Path(tmp)/'invalid','https://presentation-ai-pilot.example.workers.dev',5,False,limit)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid beta limit accepted')
    assert 'enabled:true' in (target/'public'/'hosted-config.js').read_text()
    assert not (target/'public'/'server.py').exists()
    assert 'Disallow: /' in (target/'public'/'robots.txt').read_text()
    for name in ('index.html','about.html'):
        assert 'name="robots" content="noindex, nofollow"' in (target/'public'/name).read_text(encoding='utf-8')
        assert 'name="robots" content="index, follow"' in (ROOT/name).read_text(encoding='utf-8')
script=r"""
import assert from 'node:assert/strict';
import worker,{DailyQuota,MODEL,payload,checkedOutput} from './deployment/cloudflare/worker.mjs';
import {webcrypto} from 'node:crypto';
if(!globalThis.crypto)globalThis.crypto=webcrypto;
const origin='https://presentation-ai-pilot.example.workers.dev';
const password='private-test-password-123456789';
const headers={Authorization:'Basic '+btoa('pilot:'+password),Origin:origin,'Content-Type':'application/json'};
const memory=new Map();
const storage={transaction:async fn=>fn({get:async k=>memory.get(k),put:async(k,v)=>memory.set(k,v)})};
const counter=new DailyQuota({storage});
let calls=0;
const env={PILOT_PASSWORD:password,PUBLIC_ORIGIN:origin,DAILY_CALLS:'3',WORKER_REVISION:'a'.repeat(64),
 QUOTA:{idFromName:n=>n,get:n=>({fetch:(url,opts)=>counter.fetch(new Request(url,opts))})},
 ASSETS:{fetch:async r=>{assert(!r.headers.has('Authorization'));return new Response('asset')}},
 AI:{run:async(model,p)=>{calls++;assert.equal(model,MODEL);const d=JSON.parse(p.messages[1].content);assert.equal(p.response_format.type,'json_schema');if(d.count)return {response:{slides:Array.from({length:d.count},(_,i)=>({heading:'Тема '+i,body:i?'Тезис '+i:'',notes:'',quote:i===1?'Выпуск 120 тонн.':'несуществующая цитата'}))}};if(d.question)return {response:{answer:'Ответ'}};return {response:{text:'Выпуск 999 тонн.'}}}}
};
const send=(path,body,h=headers)=>worker.fetch(new Request(origin+'/api/public/'+path,{method:body?'POST':'GET',headers:h,...(body?{body:JSON.stringify(body)}:{})}),env);
assert.equal((await worker.fetch(new Request(origin),{...env,PILOT_PASSWORD:''})).status,503);
assert.equal((await send('status',null,{})).status,401);
for(const path of ['/','/about.html','/hosted-config.js']){
 const asset=await worker.fetch(new Request(origin+path,{headers}),env);
 assert.equal(asset.status,200);
 assert.equal(asset.headers.get('X-Frame-Options'),'DENY');
 assert.equal(asset.headers.get('Referrer-Policy'),'no-referrer');
 assert.equal(asset.headers.get('X-Content-Type-Options'),'nosniff');
 assert.equal(asset.headers.get('Cache-Control'),'private, no-store');
 assert.equal(asset.headers.get('X-Robots-Tag'),'noindex, nofollow');
 assert(asset.headers.get('Content-Security-Policy').includes("frame-ancestors 'none'"));
}
const status=await send('status');assert.equal(status.status,200);
assert.equal(status.headers.get('X-Worker-Revision'),'a'.repeat(64));
assert.deepEqual(await status.json(),{ready:true});
const legacy=await worker.fetch(new Request(origin+'/api/public/status',{headers}),{...env,WORKER_REVISION:'invalid'});
assert.equal(legacy.headers.get('X-Worker-Revision'),null);
assert.equal((await send('generate',{topic:'Тема',count:5,model:'other'})).status,422);
assert.equal((await send('generate',{topic:'Тема',count:5},{...headers,Origin:'https://other.example'})).status,403);
assert.equal(calls,0);
const first=await send('generate',{topic:'Тема',count:5,material:'Выпуск 120 тонн.'});
assert.equal(first.status,200);
const deck=await first.json();assert.equal(deck.slides.length,5);assert(deck.slides[1].source.includes('120 тонн'));assert.equal(deck.slides[2].source,'');
assert.equal((await send('chat',{question:'Вопрос',context:'',history:[]})).status,200);
assert.equal((await send('revise-text',{original:'Выпуск 120 тонн.',instruction:'Уточни',limit:100})).status,422);
assert.equal((await send('chat',{question:'Вопрос',context:'',history:[]})).status,429);
assert.equal(calls,3);
const today=new Date().toISOString().slice(0,10);
for(const corrupt of [null,{}, {day:today,used:-1},{day:today,used:'0'},{day:'9999-12-31',used:0},{day:'broken',used:0}]){
 memory.set('daily',corrupt);
 assert.equal((await send('chat',{question:'Вопрос',context:'',history:[]})).status,503);
 assert.deepEqual(memory.get('daily'),corrupt);
}
assert.equal(calls,3);
memory.set('daily',{day:'2000-01-01',used:3});
assert.equal((await send('chat',{question:'Вопрос',context:'',history:[]})).status,200);
assert.deepEqual(memory.get('daily'),{day:today,used:1});
assert.equal(calls,4);

// A separately enabled editor pilot shares the original daily quota.
// Origin alone is never sufficient; neither Basic credentials nor cookies
// grant cross-origin access to the inference routes.
const editor='https://strelkov23.github.io',editorToken='editor-test-token-12345678901234567890';
const external={...env,EDITOR_ORIGIN:editor,EDITOR_API_TOKEN:editorToken,EDITOR_PILOT_ENABLED:'true'};
const request=(path,method,headers,body,settings=external)=>worker.fetch(
 new Request(origin+path,{method,headers,...(body===undefined?{}:{body:JSON.stringify(body)})}),settings);
const route='/api/public/chat',message={question:'Вопрос',context:'',history:[]};
const preflight={Origin:editor,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'authorization,content-type'};
const access={Origin:editor,Authorization:'Bearer '+editorToken,'Content-Type':'application/json'};
const beforeExternal=calls;
const pre=await request(route,'OPTIONS',preflight);
assert.equal(pre.status,204);
assert.equal(pre.headers.get('Access-Control-Allow-Origin'),editor);
assert.equal(pre.headers.get('Access-Control-Allow-Credentials'),null);
assert.equal(pre.headers.get('Access-Control-Allow-Methods'),'POST');
assert.equal((await request(route,'OPTIONS',{...preflight,'Access-Control-Request-Headers':'x-unknown'})).status,403);
assert.equal((await request(route,'OPTIONS',{...preflight,'Access-Control-Request-Method':'DELETE'})).status,403);
assert.equal((await request(route,'OPTIONS',{...preflight,Origin:'https://other.example'})).headers.get('Access-Control-Allow-Origin'),null);
assert.equal((await request(route,'POST',{Origin:editor,'Content-Type':'application/json'},message)).status,401);
assert.equal((await request(route,'POST',{...access,Authorization:headers.Authorization},message)).status,401);
assert.equal((await request(route,'POST',{...access,Authorization:'Bearer wrong-token'},message)).status,401);
assert.equal((await request(route,'POST',access,message,env)).status,401);
assert.equal((await request(route,'POST',access,message,{...external,EDITOR_PILOT_ENABLED:'false'})).status,401);
assert.equal((await request(route,'POST',access,message,{...external,EDITOR_API_TOKEN:password})).status,401);
assert.equal((await request('/','GET',access)).status,401);
assert.equal((await request('/api/private','GET',access)).status,404);
assert.equal((await request('/api/public/status','GET',access)).status,200);
assert.equal(calls,beforeExternal);
const result=await request(route,'POST',access,message);
assert.equal(result.status,200);
assert.equal(result.headers.get('Access-Control-Allow-Origin'),editor);
assert.equal((await result.json()).answer,'Ответ');
assert.equal(calls,beforeExternal+1);
assert.equal((await send('chat',message)).status,200);
const exhausted=await request(route,'POST',access,message);
assert.equal(exhausted.status,429);
assert.equal(exhausted.headers.get('Access-Control-Allow-Origin'),editor);
assert.equal(calls,beforeExternal+2);

// Anonymous beta: opt-in, no fallback after invalid credentials, bounded
// per-address and global budgets. Synthetic edge headers only in this test.
memory.clear();
const beta={...external,DAILY_CALLS:'5',PUBLIC_EDITOR_BETA:'true',PUBLIC_DAILY_CALLS:'3'};
const anon=ip=>({Origin:editor,'Content-Type':'application/json','CF-Connecting-IP':ip});
const beforeBeta=calls;
assert.equal((await request(route,'POST',anon('192.0.2.1'),message,external)).status,401);
assert.equal((await request(route,'POST',{Origin:editor,'Content-Type':'application/json'},message,beta)).status,403);
assert.equal((await request(route,'POST',{...anon('192.0.2.1'),Authorization:'Bearer invalid'},message,beta)).status,401);
assert.equal((await request('/api/public/status','GET',{Origin:editor},undefined,beta)).status,200);
assert.equal(calls,beforeBeta);
assert.equal((await request(route,'POST',anon('192.0.2.1'),message,beta)).status,200);
assert.equal((await request(route,'POST',anon('192.0.2.1'),message,beta)).status,429);
let state=memory.get('public-daily');
const client=Object.keys(state.clients)[0];
assert.match(client,/^[a-f0-9]{64}$/);
assert(!JSON.stringify(state).includes('192.0.2.1'));
state.clients[client].last-=31000;
assert.equal((await request(route,'POST',anon('192.0.2.1'),message,beta)).status,200);
state=memory.get('public-daily');
state.clients[client].last-=31000;
assert.equal((await request(route,'POST',anon('192.0.2.1'),message,beta)).status,429);
assert.equal((await request(route,'POST',anon('192.0.2.2'),message,beta)).status,200);
assert.equal((await request(route,'POST',anon('192.0.2.3'),message,beta)).status,429);
assert.equal(calls,beforeBeta+3);
assert.equal(memory.get('daily').used,3);
assert.equal(memory.get('public-daily').used,3);
assert.equal((await request(route,'POST',access,message,beta)).status,200);
assert.equal(memory.get('daily').used,4);
assert.equal(memory.get('public-daily').used,3);
memory.clear();
memory.set('public-daily',{day:today,used:1,clients:{}});
assert.equal((await request(route,'POST',anon('192.0.2.1'),message,beta)).status,503);
assert.equal(calls,beforeBeta+4);

assert.throws(()=>checkedOutput('chat',{}, {response:{answer:'Текст'},finish_reason:'length'}));
// Real providers may wrap JSON, omit optional metadata or exceed the
// recommended slide length while still returning complete usable content.
const recoveryData=payload('generate',{topic:'Тест',count:5,material:'Точная цитата из материала.'});
const freshRows=()=>Array.from({length:5},(_,i)=>({heading:i===1?'Введение':'Тема '+i,body:i?'Самостоятельный тезис '+i:'',notes:'',quote:''}));
const rows=freshRows();delete rows[0].body;delete rows[1].notes;delete rows[2].quote;
rows[3].quote='Точная цитата из материала.';
rows[4].body='Длинный тезис '.repeat(60)+'Конец.';rows[4].notes='Заметки '.repeat(120);rows[4].extra='ignored';
const normalizedDeck=checkedOutput('generate',recoveryData,{response:'\x60\x60\x60json\n'+JSON.stringify({slides:rows})+'\n\x60\x60\x60'});
assert.equal(normalizedDeck.slides.length,5);assert.equal(normalizedDeck.slides[0].body,'');
assert.equal(normalizedDeck.slides[1].notes,'');assert.equal(normalizedDeck.slides[2].source,'');
assert(normalizedDeck.slides[3].source.includes('Точная цитата'));assert.equal(normalizedDeck.slides[4].body,rows[4].body);
assert.equal(normalizedDeck.slides[4].notes,rows[4].notes.trim());assert.deepEqual(normalizedDeck.report.generic_headings,[2]);
assert.deepEqual(normalizedDeck.report.long_body,[5]);assert(!('extra' in normalizedDeck.slides[4]));
for(const [raw,expected] of [
 [{response:{slides:freshRows().slice(0,4)}},/4 из 5/],
 [{response:{slides:freshRows()},finish_reason:'length'},/ограничения длины/],
 [{response:'{broken'},/формат/],
 [{response:{slides:freshRows().map((r,i)=>i===1?{...r,body:''}:r)}},/слайда 2/],
 [{response:{slides:freshRows().map((r,i)=>i===2?{...r,heading:'Введение'}:r)}},/повторил/],
 [{response:{slides:freshRows().map((r,i)=>i===3?{...r,body:'а'.repeat(1501)}:r)}},/слайда 4/]
])assert.throws(()=>checkedOutput('generate',recoveryData,raw),expected);

// Provider-envelope and literal thesis-array compatibility; no model calls.
const ordinary={slides:freshRows()};
for(const raw of [JSON.stringify(ordinary),ordinary,{choices:[{message:{content:JSON.stringify(ordinary)}}]}]){
 assert.equal(checkedOutput('generate',recoveryData,raw).slides.length,5);
}
const arrayRows=freshRows();arrayRows[1].body=[' Первый тезис. ',' Второй тезис. '];
assert.equal(checkedOutput('generate',recoveryData,{response:{slides:arrayRows}}).slides[1].body,'Первый тезис.\nВторой тезис.');
for(const bad of [[],[''],['Тезис',7],['Тезис',{}],['1','2','3','4','5'],['а'.repeat(1000),'б'.repeat(1000)]]){
 const invalidRows=freshRows();invalidRows[1].body=bad;
 assert.throws(()=>checkedOutput('generate',recoveryData,{response:{slides:invalidRows}}),/слайда 2/);
}
assert.throws(()=>checkedOutput('generate',recoveryData,JSON.stringify({slides:freshRows().slice(0,4)})),/4 из 5/);
assert.throws(()=>checkedOutput('generate',recoveryData,{...ordinary,finish_reason:'length'}),/ограничения длины/);
assert.throws(()=>checkedOutput('generate',recoveryData,{response:'{broken',slides:freshRows()}),/формат/);
assert.equal(checkedOutput('chat',{},'{"answer":"Ответ"}').answer,'Ответ');
const adapterRows=freshRows(),adapterJson=JSON.stringify({slides:adapterRows});
for(const raw of [adapterRows,{response:adapterRows},JSON.stringify(adapterRows),{choices:[{message:{content:[{type:'text',text:adapterJson}]}}]},{response:[{type:'text',text:adapterJson}]},{response:JSON.stringify(adapterRows),finish_reason:'length'}]){
 const deck=checkedOutput('generate',recoveryData,raw);assert.equal(deck.slides.length,5);assert.equal(deck.slides[1].body,adapterRows[1].body);
}
for(const raw of [adapterRows.slice(0,4),{response:[{type:'text',text:adapterJson},{type:'text',text:adapterJson}]},{response:[{type:'reasoning',text:adapterJson}]},{response:[{type:'text',text:adapterJson,extra:true}]},{response:[{type:'text',text:'{"slides":['}]}])assert.throws(()=>checkedOutput('generate',recoveryData,raw));
assert.throws(()=>checkedOutput('chat',{},[{answer:'Ответ'}]));

// Recover only complete slide objects, never unfinished text.
for(const count of [5,10,15,20]){
 const requestData=payload('generate',{topic:'Большой доклад',count});
 const slides=Array.from({length:count},(_,i)=>({heading:'Раздел '+i,body:i?'Тезис '+i:'',notes:'Символы } ] внутри строки',quote:''}));
 const full=JSON.stringify({slides});
 for(const text of [full,full.slice(0,-1),full.slice(0,-2)]){
  const res=checkedOutput('generate',requestData,{response:text,finish_reason:'length'});
  assert.equal(res.slides.length,count);
  assert.equal(res.slides[count-1].notes,slides[count-1].notes);
 }
 assert.equal(checkedOutput('generate',requestData,{response:full.slice(0,-2)}).slides.length,count);
 const bare=JSON.stringify(slides);
 for(const finish_reason of ['length','stop']){
  const recovered=checkedOutput('generate',requestData,{response:bare.slice(0,-1),finish_reason});
  assert.equal(recovered.slides.length,count);
  assert.equal(recovered.slides.at(-1).notes,slides.at(-1).notes);
 }
 for(const text of [bare.slice(0,-2),bare.slice(0,-10),JSON.stringify(slides.slice(0,-1)).slice(0,-1)]){
  assert.throws(()=>checkedOutput('generate',requestData,{response:text,finish_reason:'length'}),/ограничения длины/);
 }
 for(const text of [full.slice(0,-3),full.slice(0,-10),JSON.stringify({slides:slides.slice(0,-1)}).slice(0,-2),JSON.stringify({slides,extra:true}).slice(0,-1)]){
  assert.throws(()=>checkedOutput('generate',requestData,{response:text,finish_reason:'length'}),/ограничения длины/);
 }
}
assert.throws(()=>checkedOutput('generate',recoveryData,{response:'{"slides":[{"heading":"Тема","body":"незаконченный'}),/формат/);

assert.throws(()=>payload('chat',{question:'Вопрос',context:'',history:[{role:'system',content:'x'}]}));
// Documented provider schema failure is a single charged attempt, never a retry.
memory.clear();
let formatCalls=0;
const formatEnv={...env,AI:{run:async()=>{formatCalls++;throw Error("JSON Mode couldn't be met");}}};
const formatRequest=new Request(origin+'/api/public/generate',{method:'POST',headers,body:JSON.stringify({topic:'Тест формата',count:5})});
const formatResponse=await worker.fetch(formatRequest,formatEnv);
assert.equal(formatResponse.status,422);
assert((await formatResponse.json()).error.includes('структуру презентации'));
assert.equal(formatCalls,1);
assert.equal(memory.get('daily').used,1);
console.log('PASS: closed pilot, fixed model, bounded routes, literal citation, numeric guard and durable quota');
"""
subprocess.run(['node','--input-type=module','-e',script],cwd=ROOT,check=True)
