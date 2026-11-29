"""Verify multiple licensed images are distributed without replacing slide content."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./opensources.js');
const assert=require('node:assert/strict');
const api=PresentationOpenSources;
const article={id:123,imageName:'First.jpg'};
const names=['First.jpg','Second.jpg','Third.jpg'];
global.fetch=async(url)=>{
 const u=new URL(url);
 if(u.hostname==='ru.wikipedia.org')return {ok:true,json:async()=>({query:{pages:[{images:names.map(n=>({title:'Файл:'+n}))}]}})};
 if(u.hostname==='commons.wikimedia.org')return {ok:true,json:async()=>({query:{pages:names.map(name=>({title:'File:'+name,imageinfo:[{mime:'image/jpeg',thumburl:'https://thumb.wikimedia.org/wikipedia/commons/thumb/a/ab/'+name+'/800px-'+name,extmetadata:{Artist:{value:'Author '+name},LicenseShortName:{value:'CC BY-SA 4.0'},LicenseUrl:{value:'https://creativecommons.org/licenses/by-sa/4.0/'}}}]}))}})};
 if(u.hostname==='thumb.wikimedia.org')return new Response(new Uint8Array([255,216,255,Math.max(1,names.findIndex(n=>u.pathname.includes(n))+1)]),{headers:{'content-type':'image/jpeg'}});
 throw Error('Unexpected host');
};
let sameBitmap=false;
global.encodeLocalPhoto=async blob=>({data:'data:image/jpeg;base64,'+(sameBitmap?'AAAA':Buffer.from(await blob.arrayBuffer()).toString('base64')),width:800,height:500});
global.validImage=()=>true;
window.creationImageAlternatives=(s)=>[{slide:s}];
window.recommendCreationImageLayout=()=>0;
const original={slides:Array.from({length:15},(_,i)=>({layout:i?'body':'title',heading:'Section '+i,body:'Existing content '+i,source:'Text source',notes:'Original note'}))};
(async()=>{
 assert.equal(api.illustrationLimit(5),1);assert.equal(api.illustrationLimit(10),2);assert.equal(api.illustrationLimit(20),3);
 const output=await api.illustrateDeck(original,article,{});
 assert.equal(output.count,3);
 const shown=output.deck.slides.map((s,i)=>({s,i})).filter(v=>v.s.image);
 assert.equal(shown.length,3);assert.ok(shown[0].i>=2&&shown[0].i<=5);assert.ok(shown[2].i>=10);
 assert.equal(new Set(shown.map(v=>v.s.imageAlt)).size,3);
 for(let i=0;i<original.slides.length;i++){
  assert.equal(output.deck.slides[i].body,original.slides[i].body);
  assert.equal(output.deck.slides[i].heading,original.slides[i].heading);
  assert.equal(output.deck.slides[i].source,original.slides[i].source);
  assert.ok(output.deck.slides[i].notes.startsWith(original.slides[i].notes));
 }
 assert.ok(shown.every(v=>v.s.notes.includes('Автор:')&&v.s.notes.includes('Лицензия:')&&v.s.notes.includes('Страница файла:')));
 assert.ok(original.slides.every(s=>!s.image));
 const smaller={slides:original.slides.slice(0,5)};
 assert.equal((await api.illustrateDeck(smaller,article,{})).count,1);
 sameBitmap=true;
 assert.equal((await api.illustrateDeck(original,article,{})).count,1);
 const withExisting={slides:original.slides.map((s,i)=>i===0?{...s,layout:'free',elements:[{kind:'photo',image:'data:image/jpeg;base64,AAAA'}]}:s)};
 assert.equal((await api.illustrateDeck(withExisting,article,{})).count,0);
 sameBitmap=false;
 const fullNotes={slides:original.slides.map(s=>({...s,notes:'N'.repeat(9999)}))};
 const untouched=await api.illustrateDeck(fullNotes,article,{});
 assert.equal(untouched.added,false);
 assert.equal(untouched.deck,fullNotes);
 let n=0;
 const cancelled=await api.illustrateDeck(original,article,{},()=>++n<4);
 assert.equal(cancelled.added,false);assert.equal(cancelled.deck,original);
 console.log('PASS: bounded distributed illustrations, source preservation, cancellation and immutable input');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
