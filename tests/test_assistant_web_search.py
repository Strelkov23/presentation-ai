"""Bounded Wikipedia lookup uses one allowlisted request and literal excerpts."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./opensources.js');
const assert=require('node:assert/strict');
const good='Планирование производства связывает потребности предприятий с доступными производственными ресурсами. Оно позволяет согласовывать задачи между подразделениями организации.';
(async()=>{
 let calls=0;
 const results=await PresentationOpenSources.searchArticles('планирование',async(url,options)=>{
  calls++;const u=new URL(url);
  assert.equal(u.origin,'https://ru.wikipedia.org');
  assert.equal(u.searchParams.get('generator'),'search');
  assert.equal(u.searchParams.get('gsrsearch'),'планирование');
  assert.equal(u.searchParams.get('gsrlimit'),'4');
  assert.equal(u.searchParams.get('exintro'),'1');
  assert.equal(options.credentials,'omit');
  return {ok:true,json:async()=>({query:{pages:[
    {pageid:1,ns:0,index:2,title:'Планирование производства',extract:good},
    {pageid:2,ns:0,index:1,title:'Планирование',pageprops:{disambiguation:''},extract:good},
    {pageid:3,ns:1,index:3,title:'Обсуждение: Планирование',extract:good},
    {pageid:4,ns:0,index:4,title:'Природа',extract:'Леса и реки являются важными компонентами природной среды и обеспечивают условия для жизни разнообразных организмов.'}
  ]}})};
 });
 assert.equal(calls,1);assert.equal(results.length,1);assert.equal(results[0].pageId,1);
 assert(good.includes(results[0].excerpt));
 assert.equal(results[0].title,'Планирование производства');
 await assert.rejects(()=>PresentationOpenSources.searchArticles('x'.repeat(181),async()=>{throw Error('unexpected')}));
 console.log('PASS: bounded encyclopedic search, namespace, disambiguation, literal excerpt');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
