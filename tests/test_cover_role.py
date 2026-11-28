"""Term coverage tracks slide roles rather than the position of a cover."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
src=(root/'ai.js').read_text(encoding='utf-8')
code=src[src.index('function currentTermCoverage('):src.index('window.currentTermCoverage=')]
checks=r"""
const assert=require('node:assert/strict');
const title={layout:'title',heading:'Понятие',body:'Подзаголовок',notes:''};
const body={layout:'body',heading:'Понятие',body:'Объяснение',notes:''};
const free={layout:'free',heading:'Понятие',body:'Подзаголовок',notes:'',cover:true,elements:[{kind:'text',text:'Понятие'}]};
const legacy={layout:'free',heading:'Понятие',body:'',notes:'',elements:[{kind:'text',text:'Понятие'}]};
const independent={...legacy,heading:'Тема',elements:[{kind:'text',text:'Понятие'}]};
const covered=slides=>currentTermCoverage({slides},['понятие']).matches[0].slides;
assert.deepEqual(covered([body,title]),[1]);
assert.deepEqual(covered([title,body]),[2]);
assert.deepEqual(covered([body,free]),[1]);
assert.deepEqual(covered([free,body]),[2]);
assert.deepEqual(covered([legacy,body]),[2]);
assert.deepEqual(covered([independent,title]),[1]);
assert.deepEqual(covered([body]),[1]);
assert.deepEqual(covered([title,free]),[]);
console.log('PASS: eight slide-role coverage cases');
"""
subprocess.run(['node','-e',code+checks],check=True)
