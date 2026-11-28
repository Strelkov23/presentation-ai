"""Partial generation must be explicit, preserve valid slides, and never replace the project on failure."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./browserai.js');
const assert=require('node:assert/strict');
const ai=PresentationBrowserAI;
(async()=>{
 let calls=0;
 const plan={subtitle:'Экономика',outline:['А','Б','В','Г'].map(heading=>({heading,purpose:heading}))};
 try{
  await ai.buildDeck({topic:'Госплан',count:5},async(prompt,n)=>{
   const data=JSON.parse(prompt.slice(prompt.lastIndexOf('\n')+1));
   calls++;
   if(calls===1)return JSON.stringify({slides:data.planned.map(s=>({heading:s.heading,body:'Объяснение '+s.heading}))});
   return 'нет ответа';
  },()=>{},()=>true,plan);
  assert.fail('Expected generation error');
 }catch(e){
  assert.ok(e.partialDeck);
  assert.equal(e.partialDeck.requestedCount,5);
  assert.equal(e.partialDeck.slides.length,3);
  assert.deepEqual(e.partialDeck.slides.map(s=>s.heading),['Госплан','А','Б']);
  assert.ok(e.partialDeck.warning.includes('3 из 5'));
 }
 try{
  await ai.buildDeck({topic:'Госплан',count:5},async()=>'',()=>{},()=>true,plan);
  assert.fail('Expected generation error');
 }catch(e){assert.ok(!e.partialDeck)}
 console.log('PASS: preserve verified partial output without automatic success');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
