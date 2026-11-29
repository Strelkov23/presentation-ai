"""Open-source fallback uses real source excerpts, attribution and no invented material."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./opensources.js');
const assert=require('node:assert/strict');
const api=PresentationOpenSources;
(async()=>{
 const article={pageid:123,title:'Госплан',extract:'Государственный орган участвовал в составлении планов хозяйственного развития. Его работа включала согласование различных отраслей.\n== История ==\nПланы разрабатывались на основании сведений о производстве и потребностях. Согласование зависело от полноты исходных данных.\n== Методы ==\nПланирование предполагало сопоставление имеющихся ресурсов с поставленными хозяйственными задачами.\n== Ограничения ==\nНеполная информация могла затруднять сопоставление результатов хозяйственной деятельности с планами.\n== Литература ==\nЭто библиографическая запись, которая не должна становиться содержательным слайдом презентации.'};
 const requests=[];
 const fetched=await api.findArticle('Госплан',async(url,options)=>{
  requests.push(new URL(url));assert.equal(options.credentials,'omit');assert.equal(options.referrerPolicy,'no-referrer');
  return {ok:true,json:async()=>requests.length===1?{query:{search:[{pageid:123,title:'Госплан'}]}}:{query:{pages:[article]}}};
 });
 assert.equal(requests[0].searchParams.get('srsearch'),'Госплан');
 assert.equal(requests[1].searchParams.get('pageids'),'123');
 const d=api.buildDeck('Госплан',fetched,5);
 assert.equal(d.slides.length,5);
 assert.ok(d.slides.slice(1).every(s=>article.extract.includes(s.body)&&s.source.includes('curid=123')&&s.notes.includes('CC BY-SA')));
 assert.ok(!d.slides.some(s=>s.body.includes('библиографическая')));
 assert.equal(api.buildDeck('Госплан',fetched,20).slides.length,5);
 await assert.rejects(api.findArticle('Госплан',async(url)=>({ok:true,json:async()=>new URL(url).searchParams.has('list')?{query:{search:[{pageid:123,title:'Госплан'}]}}:{query:{pages:[{...article,pageprops:{disambiguation:''}}]}}})),/неоднозначна/);
 assert.throws(()=>api.buildDeck('Госплан',{id:123,title:'Госплан',extract:'Коротко.'},5));
 console.log('PASS: public search, exact excerpts, attribution, no filler and disambiguation rejection');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
