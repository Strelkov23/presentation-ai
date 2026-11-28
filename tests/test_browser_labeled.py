"""Verify non-JSON fallback without pretending that mock completions are real inference."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./browserai.js');
const assert=require('node:assert/strict');
const ai=PresentationBrowserAI;
(async()=>{
 const headings=['Назначение','Организация','Методы','Ограничения'];
 const plan={outline:headings.map(heading=>({heading,purpose:heading})),subtitle:'Планирование'};
 let plain=0;
 const deck=await ai.buildDeck({topic:'Госплан',count:5,material:'Проверяемый фрагмент материала'},async(prompt,n)=>{
  if(!prompt.includes('ЗАГОЛОВОК:'))return '{"slides":[';
  const data=JSON.parse(prompt.slice(prompt.lastIndexOf('\n')+1));
  plain++;
  return 'ЗАГОЛОВОК: '+data.planned[0].heading+'\nТЕЗИСЫ: Объяснение понятия\nВторой тезис\nЗАМЕТКИ: Дополнение\nЦИТАТА: Проверяемый фрагмент\nКОНЕЦ';
 },()=>{},()=>true,plan);
 assert.equal(plain,4);
 assert.deepEqual(deck.slides.slice(1).map(s=>s.heading),headings);
 assert.ok(deck.slides.slice(1).every(s=>s.body.includes('Второй тезис')&&s.source.includes('Проверяемый фрагмент')));
 assert.throws(()=>ai.parseLabeledSlide('ЗАГОЛОВОК: А\nТЕЗИСЫ: Б',''));
 assert.throws(()=>ai.parseLabeledSlide('ЗАГОЛОВОК: А\nТЕЗИСЫ: Б\nЗАГОЛОВОК: В\nКОНЕЦ',''));
 assert.throws(()=>ai.parseLabeledSlide('ЗАГОЛОВОК: А\nТЕЗИСЫ: Б\nКОНЕЦ\nЛишнее',''));
 assert.equal(ai.parseLabeledSlide('ЗАГОЛОВОК: А\nТЕЗИСЫ: Б\nЦИТАТА: вымышленная выдержка\nКОНЕЦ','').source,'');
 console.log('PASS: labeled format recovery, exact counts, verified quotes, reject incomplete output');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
