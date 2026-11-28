"""Verify direct free-canvas field edits without a DOM, using production code."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
src=(root/'app.js').read_text(encoding='utf-8')
code=src[src.index('function freeFieldObject('):src.index('function syncFieldEditors(')]
checks=r"""
const assert=require('node:assert/strict');
const base={layout:'free',heading:'Title',kicker:'Kicker',body:'Body',source:'Source',elements:[
 {kind:'text',text:'Title'},{kind:'text',text:'Kicker'},{kind:'text',text:'Body'},{kind:'text',text:'Source'}
]};
const snapshot=JSON.stringify(base);
assert.equal(freeFieldObject(base,'heading'),0);
assert.equal(freeFieldObject(base,'body'),2);
assert.equal(freeFieldObject(base,'source'),3);
for(const key of ['heading','body','source','kicker']){
 const index=freeFieldObject(base,key),next=freeFieldEdit(base,key,'Edited');
 assert.equal(next[key],'Edited');
 assert.equal(next.elements[index].text,'Edited');
}
assert.equal(JSON.stringify(base),snapshot);
assert.equal(freeFieldEdit(base,'body','x'.repeat(501)),null);
assert.equal(freeFieldEdit(base,'heading',''),null);
assert.equal(freeFieldEdit({...base,body:'Title'},'heading','New'),null);
assert.equal(freeFieldEdit({...base,elements:[...base.elements,{kind:'text',text:'Title'}]},'heading','New'),null);
for(const patch of [{hidden:true},{locked:true},{opacity:0}]){
 assert.equal(freeFieldEdit({...base,elements:[{...base.elements[0],...patch},...base.elements.slice(1)]},'heading','New'),null);
}
assert.equal(freeFieldEdit({...base,body:'Part A\nPart B'},'body','New'),null);
for(const body of ['Title\nPart B','Label: Title']){
 assert.equal(freeFieldEdit({...base,body},'heading','New'),null);
}
const label={...base,heading:'Title:',body:'Title: Value',elements:[{kind:'text',text:'Title:'},...base.elements.slice(1)]};
assert.equal(freeFieldEdit(label,'heading','New'),null);
assert.equal(freeFieldEdit({...base,layout:'body'},'heading','New'),null);
assert.equal(freeFieldEdit({...base,elements:[{...base.elements[0],group:'g'},...base.elements.slice(1),{kind:'rect',group:'g',locked:true}]},'heading','New'),null);
assert.equal(freeFieldEdit({...base,source:''},'source','New'),null);
console.log('PASS: direct canvas field synchronization, protected objects, ambiguous fields and source immutability');
"""
subprocess.run(['node','-e',code+checks],check=True)
