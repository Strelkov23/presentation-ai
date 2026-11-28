"""Regression for the reported WebLLM grammar failure and single-slide recovery."""
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./browserai.js');
const assert=require('node:assert/strict');
const ai=PresentationBrowserAI;
(async()=>{
 const calls=[];
 const title='Госплан';
 const headings=['Назначение','Организация','Методы','Ограничения'];
 let failures=0;
 const engine={chat:{completions:{create:async request=>{
  calls.push(request);
  if('response_format' in request)throw Error("Failed to initialize the grammar matcher for response format 'json_object': Cannot pass non-string to std::string");
  const prompt=request.messages[1].content;
  let content;
  if(prompt.startsWith('Разработай'))content=JSON.stringify({subtitle:'Планирование экономики',outline:headings.map(heading=>({heading,purpose:'Раскрыть '+heading}))});
  else {
   const d=JSON.parse(prompt.slice(prompt.lastIndexOf('\n')+1));
   if(d.planned.length===2&&failures++<2)content='{"slides":[';
   else content='Готово:\n'+JSON.stringify({slides:d.planned.map(s=>({heading:s.heading,body:'Объяснение '+s.heading,quote:'Вымышленная цитата'}))});
  }
  return {choices:[{finish_reason:'stop',message:{content}}]};
 }}}};
 const result=await ai.generateWithEngine({topic:title,count:5,material:'Исходный материал',model:'1.5b'},engine);
 assert.equal(result.slides.length,5);
 assert.equal(result.slides[0].body,'Планирование экономики');
 assert.deepEqual(result.slides.slice(1).map(s=>s.heading),headings);
 assert.ok(result.slides.every(s=>!s.source));
 assert.ok(calls.every(r=>!('response_format' in r)));
 assert.ok(calls.length>=6);
 assert.deepEqual(ai.readObject('prefix {"x":"{ text }"} suffix'),{x:'{ text }'});
 assert.throws(()=>ai.readObject('{"x":'));
 assert.throws(()=>ai.readObject('{"x":1} {"x":2}'));
 assert.throws(()=>ai.readObject('{"x":1} {"x":'));
 console.log('PASS: bypass grammar matcher, recover one slide at a time, validate full response');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
