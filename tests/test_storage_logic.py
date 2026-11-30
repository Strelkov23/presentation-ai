"""Run production storage/history logic in Node, without a browser or model."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
src=(root/'app.js').read_text(encoding='utf-8')
store=src[src.index('function createProjectStore('):src.index("const storage='presentation-ai-v1'")]
history=src[src.index('function persist('):src.index('function activeTheme(')]
start=src.index("$('file').onchange=")
end=src.index(';',src.index("finally{$('file').value=''}}",start))+1
importer=src[start:end]
checks=r"""
const assert=require('node:assert/strict');
let raw='{"title":"A"}',fail=false,writes=0;
const mk=()=>createProjectStore(()=>raw,v=>{if(fail)throw Error('quota');raw=v;writes++},JSON.parse,JSON.stringify,{title:'initial'});
const a=mk(),b=mk();
assert.equal(a.project.title,'A');assert(a.save(raw));assert.equal(writes,0);
assert(a.save('{"title":"B"}'));b.externalChanged();assert.equal(b.status,'conflict');
assert(!b.save('{"title":"C"}'));assert.equal(raw,'{"title":"B"}');
assert(!b.save('{"title":"C"}',true,'{"title":"A"}'));
assert.equal(b.adopt(raw).title,'B');assert(!b.dirty(raw));assert(b.save('{"title":"C"}'));
raw='{bad';const c=mk();assert.equal(c.status,'invalid');assert(!c.save('{"title":"D"}'));assert.equal(raw,'{bad');
assert(c.save('{"title":"D"}',true,raw));fail=true;assert(!c.save('{"title":"E"}'));assert.equal(c.status,'unavailable');
assert(c.dirty('{"title":"E"}'));fail=false;assert(c.save('{"title":"E"}'));assert(!c.dirty(raw));
"""
history_checks=r"""
const deck=heading=>({slides:[{heading}]});
let project=deck('A'),selected=0,lastSelected=0,lastState=JSON.stringify(project),history=[],future=[],saves=0;
const controls={undo:{},redo:{},file:{files:[],value:''}};
let typingSession=null;
const typingSaves={cancel(){},push(){}};
const $=id=>controls[id],historyButtons=()=>{},refresh=()=>{},saveLocal=()=>{saves++};
let messages=[],confirmCalls=0,applied=0;
const notice=v=>messages.push(v),validate=d=>d,confirm=()=>{confirmCalls++;return true},alert=v=>{throw Error(v)},changed=()=>{applied++};
"""
after=r"""
(async()=>{
project=deck('B');persist(false);
assert.equal(saves,0);assert.equal(history.length,1);assert.equal(JSON.parse(history[0].data).slides[0].heading,'A');
controls.undo.onclick();assert.equal(project.slides[0].heading,'A');assert.equal(saves,1);
controls.redo.onclick();assert.equal(project.slides[0].heading,'B');assert.equal(saves,2);
let release;controls.file.files=[{size:10,text:()=>new Promise(resolve=>{release=resolve})}];
const pending=controls.file.onchange();project=deck('C');release(JSON.stringify(deck('Imported')));await pending;
assert.equal(project.slides[0].heading,'C');assert.equal(confirmCalls,0);assert.equal(applied,0);
assert(messages.at(-1).includes('Проект изменился'));
controls.file.files=[{size:10,text:async()=>JSON.stringify(deck('Imported'))}];await controls.file.onchange();
assert.equal(project.slides[0].heading,'Imported');assert.equal(confirmCalls,1);assert.equal(applied,1);
console.log('PASS: 20 storage assertions and 14 history/import assertions');
})().catch(e=>{console.error(e);process.exitCode=1});
"""
subprocess.run(['node','-e',store+checks+history_checks+history+importer+after],check=True)
