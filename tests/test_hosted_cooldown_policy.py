"""Cloud client cooldown parsing and positive readiness cache regression."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'hostedai.js').read_text(encoding='utf-8')
code=src[src.index(' function retryDelay('):src.index(' function checkCooldown(')]
tests=r"""
const assert=require('node:assert/strict');
for(const [raw,want] of [['0',1],['15',15],['86400',86400],['99999',86400],[' 12 ',12],['',5],['bad',5],['-1',5],['100000',5],[undefined,5]])assert.equal(retryDelay(raw,0),want);
const now=Date.parse('Mon, 30 Nov 2026 10:00:00 GMT');
assert.equal(retryDelay('Mon, 30 Nov 2026 10:00:20 GMT',now),20);
assert.equal(retryDelay('Mon, 30 Nov 2026 09:59:00 GMT',now),1);
assert.equal(retryDelay('Wed, 02 Dec 2026 10:00:00 GMT',now),86400);
for(const code of ['quota','request','output'])assert(!readinessInvalidated({code}));
for(const code of ['network','unavailable','access',undefined])assert(readinessInvalidated({code}));
assert(readinessInvalidated(null));
console.log('PASS: bounded cooldown and readiness policy');
"""
subprocess.run(['node','-e',code+tests],cwd=ROOT,check=True)
