"""Article-bound alternative image discovery, license filtering and ordering."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./opensources.js');
const assert=require('node:assert/strict');
const api=PresentationOpenSources;
const article={id:123,imageName:'Main.jpg'};
const linked=[{images:[{title:'Файл:Main.jpg'},{title:'Файл:Flag of Example.png'},{title:'Файл:Second.jpg'},{title:'File:Third.png'},{title:'File:Diagram.svg'},{title:'File:Second.jpg'}]}];
assert.deepEqual(api.articleImageNames(article,linked),['Main.jpg','Second.jpg','Third.png']);
const image=(name,license)=>({title:'File:'+name,imageinfo:[{mime:'image/jpeg',thumburl:'https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/'+name+'/960px-'+name,extmetadata:{Artist:{value:'Author'},LicenseShortName:{value:license},LicenseUrl:{value:license==='CC BY-SA 4.0'?'https://creativecommons.org/licenses/by-sa/4.0/':'https://example.com/'}}}]});
(async()=>{
 const calls=[],diagnostics=[];
 api.onDiagnostic=d=>diagnostics.push(d);
 const results=await api.findIllustrations(article,async(url,options)=>{
  const u=new URL(url);calls.push(u);assert.equal(options.credentials,'omit');
  return {ok:true,json:async()=>u.hostname==='ru.wikipedia.org'?{query:{pages:linked}}:{query:{pages:[image('Third.png','CC BY-SA 4.0'),image('Main.jpg','CC BY-NC 4.0'),image('Second.jpg','CC BY-SA 4.0'),image('Unrelated.jpg','CC BY-SA 4.0')]}}};
 });
 assert.equal(calls.length,2);
 assert.equal(calls[0].searchParams.get('pageids'),'123');
 assert.equal(calls[1].searchParams.get('titles'),'File:Main.jpg|File:Second.jpg|File:Third.png');
 assert.deepEqual(results.map(r=>r.title),['Second.jpg','Third.png']);
 assert.equal(diagnostics.at(-1).count,2);
 assert.equal(diagnostics.find(d=>d.stage==='image-metadata-rejected').reason,'unsupported-license');
 assert.equal(calls[1].searchParams.get('iiextmetadatalanguage'),'en');
 assert.ok(api.articleImageNames({imageName:'Main.jpg'},[{images:Array.from({length:50},(_,i)=>({title:'File:Picture '+i+'.jpg'}))}]).length<=12);
 console.log('PASS: article-bound alternatives, bounded candidates, license filtering and deterministic order');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
