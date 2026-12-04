"""Browser content checks: track uncovered terms in each batch, detect duplicates honestly."""
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./browserai.js');
const assert=require('node:assert/strict');
const ai=PresentationBrowserAI;
(async()=>{
 const terms=ai.requiredTerms('Ёмкость\nемкость\nмежотраслевой баланс\nплан');
 assert.deepEqual(terms,['Ёмкость','межотраслевой баланс','план']);
 assert.throws(()=>ai.requiredTerms(Array.from({length:13},(_,i)=>'Термин '+i).join('\n')));
 const data=[];
 const deck=await ai.buildDeck({topic:'Госплан',count:5,required_terms:terms.join('\n')},async(prompt,n)=>{
  const d=JSON.parse(prompt.slice(prompt.lastIndexOf('\n')+1));data.push(d);
  return JSON.stringify({slides:data.length===1?[{heading:'Введение',body:'Емкость ресурсов',notes:'план'},{heading:'Методы',body:'Емкость ресурсов'}]:[{heading:'Согласование',body:'межотраслевой баланс'},{heading:'Итоги',body:'Планирование ресурсов'}]});
 });
 assert.deepEqual(data[0].remaining_terms,terms);
 assert.deepEqual(data[1].remaining_terms,['межотраслевой баланс','план']);
 assert.deepEqual(data[1].covered_terms,['Ёмкость']);
 assert.deepEqual(deck.report.term_coverage,{visible:['Ёмкость','межотраслевой баланс'],notes_only:['план'],absent:[]});
 assert.deepEqual(deck.report.repeated_bodies,[{slide:3,duplicates:2}]);
 assert.deepEqual(deck.report.generic_headings,[2]);
 const thesis='Планирование производства помогает согласовать потребности предприятий с доступными ресурсами.';
 const review=ai.contentReview([{heading:'Тема'},{heading:'Ресурсы',body:thesis},{heading:'Связи',body:thesis+'\nКачество качества данных требует проверки.'},{heading:'Повторы',body:'Строка одна.\nСтрока одна.'},{heading:'Ограничения',body:'Ограничения.'},{heading:'Различие',body:'Планирование производства помогает согласовать потребности предприятий с недоступными ресурсами.'}],[]);
 assert.deepEqual(review.content_defects,{repeated_theses:[3],duplicate_rows:[4],title_only:[5],duplicate_words:[3]});
 assert.match(deck.warning,/2 из 3/);
 assert.match(deck.warning,/Только в заметках: план/);
 assert.deepEqual(ai.termCoverage([{heading:'план',body:'план'},{heading:'планирование',body:'планировать',notes:''}],['план']),{visible:[],notes_only:[],absent:['план']});
 assert.deepEqual(ai.termCoverage([{},{heading:'C++',body:''}],['C++']).visible,['C++']);
 console.log('PASS: required concept tracking, literal boundaries, duplicates and honest warnings');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
