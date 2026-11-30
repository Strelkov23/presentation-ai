"""Protect the final operator quota slot and distinguish daily limits."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
test=r"""
import assert from 'node:assert/strict';
import {DailyQuota} from './deployment/cloudflare/worker.mjs';
function setup(){
 const mem=new Map();
 const q=new DailyQuota({storage:{transaction:async fn=>fn({get:async k=>mem.get(k),put:async(k,v)=>mem.set(k,v)})}});
 return {mem,run:(body,path='/reserve')=>q.fetch(new Request('https://quota.internal'+path,{method:'POST',body}))};
}
const day=new Date().toISOString().slice(0,10);
const anon=(id='a')=>JSON.stringify({limit:5,publicLimit:4,client:id.repeat(64)});
let {mem,run}=setup();
mem.set('daily',{day,used:4});
let denied=await run(anon(),'/reserve-public');
assert.equal(denied.status,429);assert.equal(denied.headers.get('X-Quota-Reason'),'daily');
assert.equal(mem.get('daily').used,4);assert(!mem.has('public-daily'));
assert.equal((await run('5')).status,204);assert.equal(mem.get('daily').used,5);
assert.equal((await run('5')).status,429);
({mem,run}=setup());mem.set('daily',{day,used:3});
assert.equal((await run(anon(),'/reserve-public')).status,204);
assert.equal(mem.get('daily').used,4);
assert.equal((await run(anon('b'),'/reserve-public')).status,429);
assert.equal((await run('5')).status,204);
console.log('PASS: operator reserve and quota reason');
"""
subprocess.run(['node','--input-type=module','-e',test],cwd=ROOT,check=True)
src=(ROOT/'hostedai.js').read_text(encoding='utf-8')
code=src[src.index(' function retryMessage('):src.index(' // Retry-After')]
subprocess.run(['node','-e',code+r"""
const assert=require('node:assert/strict');
for(const [sec,reason,substr] of [[15,'daily','Дневной лимит'],[15,'cooldown','15 сек.'],[3600,'daily','Дневной лимит'],[0,'daily','Дневной лимит'],[60,'','60 сек.'],[0,'','перегружен'],[120,'','Лимит облачного']])assert(retryMessage(sec,reason).includes(substr));
console.log('PASS: quota messages');
"""],cwd=ROOT,check=True)
