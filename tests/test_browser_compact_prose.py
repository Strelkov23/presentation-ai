"""Plain prose from a lightweight model is useful without a JSON wrapper."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./browserai.js');
const assert=require('node:assert/strict');
const ai=PresentationBrowserAI;
(async()=>{
 const q=ai.compactQuestion('Госплан',1,5);
 const prose='Госплан занимался согласованием хозяйственных задач. Он сопоставлял потребности с доступными ресурсами.';
 assert.equal(q.question,'Что такое Госплан?');
 for(const [topic,expected] of [
  ['Сравнение моделей','Что сравнивается'],
  ['Как работает Госплан','Из каких частей состоит'],
  ['Как составить баланс','Что нужно знать'],
  ['История Госплана','С чего началось']
 ]){
  assert(ai.compactQuestion(topic,1,5,'auto',true).heading.startsWith(expected));
  assert(ai.compactQuestion(topic,1,5,'auto',false).heading.startsWith('Что это такое'));
 }
 assert(ai.compactQuestion('Сравнение моделей',1,5,'learning',true).heading.startsWith('Что означает'));
 assert(ai.compactQuestion('Сравнение моделей',4,5,'auto',true).heading.startsWith('Выводы'));
 assert.equal(new Set(Array.from({length:19},(_,i)=>ai.compactQuestion('Сравнение моделей',i+1,20,'auto',true).heading)).size,19);
 const s=ai.parseCompactProse(prose,q,'Госплан');
 assert.equal(ai.parseCompactProse('Конечно! '+prose,q,'Госплан').body,prose);
 assert.equal(ai.parseCompactProse(prose+' Г',q,'Госплан').body,prose);
 assert.throws(()=>ai.parseCompactProse('Госплан занимался согласованием хозяйственных задач. Г',q,'Госплан'));
 assert.throws(()=>ai.parseCompactProse(prose+' Но вывод зависит',q,'Госплан'));
 assert.equal(s.body,prose);assert.equal(s.heading,q.heading);assert.equal(s.source,'');
 for(const bad of ['Конечно! Вот ответ на ваш вопрос с использованием формата, который вы описали. **Слайд 1: Назначение.**','Вот два примерных предложения для слайда по теме Госплан.','В соответствии с форматом ответа приведём общие рекомендации по подготовке материала.','Госплан','Заполните текст слайда и раскройте тему.', '{"body":"тезисы"}','Вопрос: как это работает? Напишите ответ.','Планирование связывает потребности с ресурсами и помогает определить']){
  assert.throws(()=>ai.parseCompactProse(bad,q,'Госплан'));
 }
 const answers=[prose,'Планирование связывает решения предприятий с общими хозяйственными задачами. Для согласования используются расчёты ресурсов и потребностей.','Согласование помогает выявлять противоречия между потребностями и возможностями производства. Оно зависит от качества исходной информации.','Планирование требует проверяемых данных и корректировки решений. Его результаты необходимо сопоставлять с фактическим выпуском.'];
 let n=0;
 const prompts=[];
 const d=await ai.buildCompactDeck({topic:'Госплан',count:5},async(p,max)=>{assert.equal(max,220);prompts.push(p);return answers[n++]});
 assert.equal(d.slides.length,5);assert.equal(n,4);assert.equal(new Set(d.slides.map(s=>s.heading)).size,5);
 assert.equal(d.slides[3].body,answers[2]);assert.ok(prompts.every(p=>p.startsWith('Ответь на вопрос для слайда.')));
 assert.ok(prompts[3].includes('Какие главные выводы'));
 console.log('PASS: natural-language answers, complete prose, role-specific questions and five-slide deck');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
