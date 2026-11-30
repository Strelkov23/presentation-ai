"""Canvas preview scheduling and scalar snapshot guards."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'index.html').read_text(encoding='utf-8')
code=src[src.index('function sameCanvasObject('):src.index('window.sameCanvasObject=')]
code+=src[src.index('function canvasFramePreview('):src.index('window.canvasFramePreview=')]
test=r"""
const assert=require('node:assert/strict');
const image='data:image/png;base64,'+'a'.repeat(1000000);
const original={kind:'photo',x:10,y:15,w:40,h:20,image,hidden:false,opacity:100,locked:false,group:'a'};
assert(sameCanvasObject(original,{...original}));
for(const key of Object.keys(original)){
 const v=original[key],replacement=typeof v==='boolean'?!v:typeof v==='number'?v+1:'different';
 assert(!sameCanvasObject({...original,[key]:replacement},original),key);
}
assert(!sameCanvasObject({...original,extra:true},original));
const {group,...rest}=original;
assert(!sameCanvasObject(rest,original));
assert(!sameCanvasObject(null,original));
assert(sameCanvasObject({a:0,b:false},{b:false,a:0}));
assert(!sameCanvasObject({a:undefined},{b:undefined}));
let queue=new Map(),seq=0,painted=[],cancelled=0;
const request=fn=>{queue.set(++seq,fn);return seq};
const cancel=id=>{queue.delete(id);cancelled++};
const drain=()=>{for(const [id,fn] of [...queue]){queue.delete(id);fn()}};
const f=canvasFramePreview(ev=>painted.push(ev.x),7,request,cancel);
for(let i=0;i<100;i++)f({pointerId:7,x:i});
assert(queue.size===1&&painted.length===0);
f({pointerId:8,x:999});drain();assert.deepEqual(painted,[99]);
f({pointerId:7,x:101});f.cancel();drain();assert(painted.length===1&&cancelled===1);
f({pointerId:7,x:102});drain();assert.deepEqual(painted,[99,102]);
f.cancel();assert.equal(queue.size,0);
f({pointerId:7,x:103});f.cancel();painted.push(104);drain();
assert.deepEqual(painted,[99,102,104]);
console.log('PASS: scalar object guards, frame coalescing and cancel semantics');
"""
subprocess.run(['node','-e',code+test],cwd=ROOT,check=True)
