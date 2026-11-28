"""Compact generation uses short real-model requests; mocked completions verify its control flow."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./browserai.js');
const assert=require('node:assert/strict');
const ai=PresentationBrowserAI;
(async()=>{
 const titles=['Назначение','Координация','Ограничения','Выводы по планированию'];
 const bodies=['Планирование связывает ресурсы с потребностями и определяет приоритеты производства.','Межотраслевой баланс помогает согласовать поставки между предприятиями.','Качество расчётов зависит от исходных данных и точности прогноза.','Сопоставление ресурсов и потребностей позволяет выявлять несогласованность решений.'];
 const data=[],progress=[];
 const request={topic:'Госплан',count:5,required_terms:'межотраслевой баланс',material:'Проверяемый фрагмент материала.'};
 const deck=await ai.buildCompactDeck(request,async(prompt,max)=>{
  assert.equal(max,360);
  const context=JSON.parse(prompt.slice(prompt.lastIndexOf('\n')+1));data.push(context);
  const i=data.length-1;
  return 'ЗАГОЛОВОК: '+titles[i]+'\nТЕЗИСЫ: '+bodies[i]+'\nЦИТАТА: вымышленная выдержка\nКОНЕЦ';
 },s=>progress.push(s));
 assert.equal(deck.slides.length,5);
 assert.equal(data.length,4);
 assert.deepEqual(deck.slides.slice(1).map(s=>s.heading),titles);
 assert.deepEqual(data[0].remaining_terms,['межотраслевой баланс']);
 assert.deepEqual(data[2].remaining_terms,[]);
 assert.equal(deck.report.term_coverage.visible.length,1);
 assert.ok(deck.slides.every(s=>!s.source));
 assert.ok(progress[0].includes('2 из 5'));
 assert.equal(data[3].previous.length,3);
 let n=0;
 try{
  await ai.buildCompactDeck(request,async()=>++n===1?'ЗАГОЛОВОК: '+titles[0]+'\nТЕЗИСЫ: '+bodies[0]+'\nКОНЕЦ':'некорректный ответ');
  assert.fail('Expected partial failure');
 }catch(e){assert.equal(e.partialDeck.slides.length,2)}
 await assert.rejects(ai.buildCompactDeck(request,async()=> 'ЗАГОЛОВОК: Введение\nТЕЗИСЫ: Текст слайда\nКОНЕЦ'),/Не удалось создать слайд 2/);
 console.log('PASS: compact generation, concept tracking, source validation, incomplete recovery and no template substitution');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
