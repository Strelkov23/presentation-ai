"""Control-flow tests of production content-preservation checks."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
src=(root/'design.js').read_text(encoding='utf-8')
code=src[src.index('function visibleTextComplete('):src.index('function compositionOptions(')]
checks=r"""
const assert=require('node:assert/strict');
const window={},lines=v=>v.split('\n').map(v=>v.trim()).filter(Boolean);
const visibleIssues=()=>[],textOverlap=()=>false;
"""
cases=r"""
const source={layout:'body',heading:'Title',kicker:'K',source:'S',notes:'N',body:'A\nB'};
const deck=(s,values)=>({...s,layout:'free',elements:values.map(v=>typeof v==='string'?{kind:'text',text:v}:v)});
const data=[
 [source,['Title','K','S','A','B'],true],
 [source,['Title','K','S','A\nB'],true],
 [{...source,body:'A\nA'},['Title','K','S','A'],false],
 [{...source,body:'A\nA'},['Title','K','S','A','A'],true],
 [{...source,heading:'A'},['A','K','S','B'],false],
 [{...source,body:'Label: A\nLabel: B'},['Title','K','S','Label:','A','Label:','B'],true],
 [{...source,body:'Label: A\nLabel: B'},['Title','K','S','Label:','A','B'],false],
 [{...source,body:'A → x → B\nB → y → C'},['Title','K','S','A','B','C','x','y'],true],
 [{...source,body:'A → x → B\nB → x → C'},['Title','K','S','A','B','C','x'],false],
 [{...source,body:'A → x → B\nB → y → C'},['Title','K','S','A','B','x','y'],false],
 [source,['Title','K','S','A',{kind:'text',text:'B',opacity:0}],false],
 [source,['Title','K','S','A',{kind:'text',text:'B',hidden:true}],false]
];
for(const [s,values,expected] of data){
 const next=deck(s,values);
 assert.equal(visibleTextComplete(s,next),expected);
 assert.equal(window.isSafeVisualTransformation(s,next),expected);
}
const ordinary=deck(source,['Title','K','S','A','B']);
const cover={...ordinary,cover:true};
assert.equal(window.compositionBase(ordinary,0).layout,'body');
assert.equal(window.compositionBase(cover,3).layout,'title');
assert.equal(window.compositionBase({...ordinary,elements:[...ordinary.elements,{kind:'text',text:'Manual'}]},0),null);
assert.equal(window.compositionBase({...ordinary,elements:ordinary.elements.map((o,i)=>({...o,locked:i===0}))},0),null);
console.log('PASS: visible text multiplicity, relation labels, and role-aware composition');
"""
subprocess.run(['node','-e',checks+code+cases],check=True)
