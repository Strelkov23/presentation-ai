"""Bounded typing writes, explicit flush and conflict-safe browser storage."""
from pathlib import Path
import subprocess
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'app.js').read_text(encoding='utf-8')
code=src[src.index('function createTypingSaveQueue('):src.index('const typingSaves=')]
code+=src[src.index('function createProjectStore('):src.index("const storage='presentation-ai-v1'")]
tests=r"""
const assert=require('node:assert/strict');
let jobs=new Map(),seq=0,writes=[];
const schedule=fn=>{jobs.set(++seq,fn);return seq},cancel=id=>jobs.delete(id);
const drain=()=>{for(const [id,fn] of [...jobs]){jobs.delete(id);fn()}};
const q=createTypingSaveQueue(v=>writes.push(v),schedule,cancel);
for(let i=0;i<100;i++)q.push(String(i));
assert(jobs.size===1&&q.pending&&writes.length===0);
drain();assert.deepEqual(writes,['99']);assert(!q.pending);
q.push('blur');assert(q.flush());drain();assert.deepEqual(writes,['99','blur']);
q.push('old');q.cancel();drain();assert.deepEqual(writes,['99','blur']);
assert(!q.flush());
let raw='{"v":"A"}',fail=false;
const mk=()=>createProjectStore(()=>raw,v=>{if(fail)throw Error('quota');raw=v},JSON.parse,JSON.stringify,{v:'initial'});
const a=mk(),b=mk(),pending=createTypingSaveQueue(v=>a.save(v),schedule,cancel);
pending.push('{"v":"local"}');assert(b.save('{"v":"external"}'));drain();
assert(raw==='{"v":"external"}'&&a.status==='conflict'&&a.dirty('{"v":"local"}'));
assert.equal(a.adopt(raw).v,'external');
pending.push('{"v":"new"}');pending.cancel();drain();assert.equal(raw,'{"v":"external"}');
fail=true;pending.push('{"v":"quota"}');pending.flush();assert.equal(a.status,'unavailable');
assert.equal(raw,'{"v":"external"}');fail=false;assert(a.save('{"v":"quota"}'));
console.log('PASS: bounded queue, flush, cancellation, conflict and quota safety');
"""
subprocess.run(['node','-e',code+tests],cwd=ROOT,check=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    context=browser.new_context()
    url='http://presentation.test/'
    html=editor_html()
    context.route(url,lambda route:route.fulfill(status=200,content_type='text/html',body=html))
    page=context.new_page()
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(url)
    result=page.evaluate(r"""()=>{
      slide().heading='Начало';changed();
      const old=Storage.prototype.setItem;let writes=0;
      Storage.prototype.setItem=function(k,v){if(k===storage)writes++;return old.call(this,k,v)};
      const input=$('heading');input.focus();
      for(const value of ['Первый','Второй','Последний']){
        input.value=value;input.dispatchEvent(new Event('input',{bubbles:true}));
      }
      const buffered=typingSaves.pending&&writes===0;
      input.blur();
      const flushed=!typingSaves.pending&&writes===1&&JSON.parse(localStorage.getItem(storage)).slides[0].heading==='Последний';
      $('undo').click();
      const undone=slide().heading==='Начало'&&JSON.parse(localStorage.getItem(storage)).slides[0].heading==='Начало';
      $('redo').click();
      const redone=slide().heading==='Последний'&&JSON.parse(localStorage.getItem(storage)).slides[0].heading==='Последний';
      Storage.prototype.setItem=old;
      return {buffered,flushed,undone,redone};
    }""")
    assert all(result.values()),result
    assert not errors,errors
    browser.close()
    print('PASS: browser input buffering, blur flush, undo and redo')
