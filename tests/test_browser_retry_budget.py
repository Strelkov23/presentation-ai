"""Compact prompt deconfliction and no futile retries after engine shutdown."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./browserai.js');
const assert=require('node:assert/strict');
const ai=PresentationBrowserAI;
(async()=>{
 const q=ai.compactQuestion('Госплан',3,5);
 const data={audience:'Студенты',task:'Объясни механизм',remaining_terms:['баланс'],previous:['Что это такое: Госплан','Как это работает: Госплан','Назначение'],material:'Фрагмент исходного материала.'};
 const first=ai.compactPrompt(data,q,false),retry=ai.compactPrompt(data,q,true);
 for(const p of [first,retry]){
  assert(p.includes(q.question));
  assert(p.includes(data.material));
  assert(p.includes('баланс'));
  assert(p.includes('Студенты'));
  assert(p.includes('Объясни механизм'));
  assert(!p.includes('Что это такое: Госплан'));
  assert(!p.includes('Как это работает: Госплан'));
  assert(!p.includes('предложениями'));
 }
 assert(first.includes('Назначение'));
 assert(!retry.includes('Назначение'));
 assert(retry.length<first.length);
 assert.notEqual(ai.compactPrompt({...data,previous:[]},q,false),ai.compactPrompt({...data,previous:[]},q,true));
 const closing=ai.compactQuestion('Госплан',4,5);
 const finalData={...data,topic:'Госплан',stage:'Содержательный вывод',previous:[]};
 const finalFirst=ai.compactPrompt(finalData,closing,false),finalRetry=ai.compactPrompt(finalData,closing,true);
 assert.notEqual(finalFirst,finalRetry);
 assert(finalRetry.includes('Какой основной вывод')&&finalRetry.includes('одним абзацем без списка'));
 for(const item of [data.material,'баланс','Студенты','Объясни механизм'])assert(finalRetry.includes(item));

 const valid='Госплан занимался согласованием хозяйственных задач. Он сопоставлял потребности с доступными ресурсами.';
 const fatal=()=>Object.assign(Error('Время ожидания истекло'),{engineStopped:true});
 let calls=0;
 try{
  await ai.buildCompactDeck({topic:'Госплан',count:5},async()=>{if(++calls===1)return valid;throw fatal()});
  assert.fail('Expected partial deck');
 }catch(e){assert.equal(e.engineStopped,true);assert.equal(e.partialDeck.slides.length,2)}
 assert.equal(calls,2);
 calls=0;
 try{
  await ai.buildDeck({topic:'Госплан',count:5},async()=>{calls++;throw fatal()});
  assert.fail('Expected stopped engine');
 }catch(e){assert.equal(e.engineStopped,true);assert(!e.partialDeck)}
 assert.equal(calls,1);
 calls=0;
 const plan={subtitle:'Экономика',outline:['А','Б','В','Г'].map(heading=>({heading,purpose:heading}))};
 try{
  await ai.buildDeck({topic:'Госплан',count:5},async()=>{if(++calls===1)return JSON.stringify({slides:[{heading:'А',body:'Первый тезис'},{heading:'Б',body:'Второй тезис'}]});throw fatal()},()=>{},()=>true,plan);
  assert.fail('Expected partial deck');
 }catch(e){assert.equal(e.engineStopped,true);assert.equal(e.partialDeck.slides.length,3)}
 assert.equal(calls,2);
 console.log('PASS: single-question retry, preserved inputs, terminal engine failure and partial output');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
