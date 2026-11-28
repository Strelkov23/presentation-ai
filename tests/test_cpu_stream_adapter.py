"""CPU message bridge and validated streaming without a GPU."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./browserai.js');
const assert=require('node:assert/strict');
const ai=PresentationBrowserAI;
class FakeWorker {
 constructor(){this.listeners={message:new Set(),error:new Set()}}
 addEventListener(k,f){this.listeners[k].add(f)}
 removeEventListener(k,f){this.listeners[k].delete(f)}
 emit(d){for(const f of this.listeners.message)f({data:d})}
 postMessage(d){assert.equal(d.kind,'cpu-generate');assert.equal(d.maxTokens,64);setTimeout(()=>{
   this.emit({kind:'cpu-delta',id:d.id+1,text:'foreign'});
   if(this.fail){this.emit({kind:'cpu-error',id:d.id,message:'test failure'});return}
   this.emit({kind:'cpu-delta',id:d.id,text:'{"x":'});
   this.emit({kind:'cpu-delta',id:d.id,text:'1}'});
   this.emit({kind:'cpu-done',id:d.id});
 },0)}
}
(async()=>{
 const w=new FakeWorker(),engine=ai.createCpuEngine(w);
 const options={firstMs:100,idleMs:100,totalMs:1000};
 const out=await ai.streamText(engine,{messages:[],max_tokens:64},()=>{},options);
 assert.deepEqual(ai.readObject(out),{x:1});
 assert.equal(w.listeners.message.size,0);
 w.fail=true;
 await assert.rejects(ai.streamText(engine,{messages:[],max_tokens:64},()=>{},options),/test failure/);
 assert.equal(w.listeners.message.size,0);
 console.log('PASS: CPU backend message isolation, streamed content, errors and cleanup');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
