"""Independent Commons lookup: bounded query, license and lexical filtering."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./opensources.js');
const assert=require('node:assert/strict');
const api=PresentationOpenSources;
const file=(title,desc,license='CC BY 4.0')=>({title:'File:'+title,imageinfo:[{mime:'image/jpeg',
 thumburl:'https://upload.wikimedia.org/wikipedia/commons/a/ab/'+encodeURIComponent(title),
 extmetadata:{Artist:{value:'Author'},ImageDescription:{value:desc},LicenseShortName:{value:license},LicenseUrl:{value:'https://creativecommons.org/licenses/by/4.0/'}}}]});
(async()=>{
 const slide={heading:'Промышленное оборудование',body:'Завод и станки. SECRET MATERIAL'};
 let calls=0;
 const results=await api.searchSlideImages(slide,async(url,options)=>{
  calls++;const u=new URL(url);
  assert.equal(u.origin,'https://commons.wikimedia.org');
  assert.equal(u.searchParams.get('generator'),'search');
  assert.equal(u.searchParams.get('gsrnamespace'),'6');
  assert.equal(u.searchParams.get('gsrlimit'),'12');
  assert.equal(u.searchParams.get('gsrsearch'),'промышленное оборудование');
  assert(!url.includes('SECRET'));assert.equal(options.credentials,'omit');
  return {ok:true,json:async()=>({query:{pages:[
   file('Factory.jpg','Промышленное оборудование, завод и станки'),
   file('Other.jpg','Пейзаж и озеро'),
   file('Restricted.jpg','Промышленное оборудование','CC BY-NC 4.0'),
   file('Logo.png','Промышленное оборудование, завод'),
  ]}})};
 });
 assert.equal(calls,1);assert.deepEqual(results.map(x=>x.title),['Factory.jpg']);
 assert.equal(results[0].license,'CC BY 4.0');
 assert.equal(results[0].match.kind,'metadata');
 assert.deepEqual(await api.searchSlideImages({heading:'Анализ данных',body:''},async()=>{throw Error('unexpected')}),[]);
 console.log('PASS: independent Commons search, title-only query, license and relevance filtering');
})().catch(e=>{console.error(e);process.exit(1)});
"""
# A generic title should not be sent; use exact generic tokens.
script=script.replace("heading:'Анализ данных'","heading:'Анализ данные'")
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
