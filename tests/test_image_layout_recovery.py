"""Test image layout recovery and visible content preservation without a model.

The standard layout measurement and free layout quality report are simulated.
This is a control-flow regression, not a visual browser test.
"""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
src=(root/'creationimages.js').read_text(encoding='utf-8')
code=src[src.index('function imageContentPreserved('):src.index('async function api(')]
checks=r"""
const assert=require('node:assert/strict');
let classic=false,allowFree=true;
const window={presentationQualityReport:()=>({flagged:!allowFree})};
const fits=()=>classic;
const imageFit=()=>({w:1,h:1});
const editorialImage=(s,t,style)=>({...s,layout:'free',image:'',elements:[
 {kind:'photo',image:s.image,alt:s.imageAlt},
 ...['heading','body','kicker','source'].filter(k=>s[k]).map((k,i)=>({kind:'text',text:s[k],group:style+'-'+i}))
]});
"""
tests=r"""
const source={layout:'image',image:'data',imageAlt:'alt',imageSide:'left',heading:'Title',body:'Body',kicker:'K',source:'S',notes:'N'};
const snapshot=JSON.stringify(source);
let options=window.creationImageAlternatives(source,{},0);
assert.equal(options.length,6);
assert(options.every(o=>o.slide.layout==='free'));
assert(options.every(o=>window.creationImageContentPreserved(source,o.slide)));
assert(window.recommendCreationImageLayout(source,options,0)>=0);
assert.equal(JSON.stringify(source),snapshot);
allowFree=false;
assert.equal(window.creationImageAlternatives(source,{},0).length,0);
assert.equal(window.recommendCreationImageLayout(source,[],0),-1);
classic=true;
options=window.creationImageAlternatives(source,{},0);
assert.equal(options.length,2);
assert.equal(options[0].slide,source);
const repeated={...source,heading:'Same',body:'Same',kicker:'',source:''};
const free={...repeated,layout:'free',image:'',elements:[{kind:'photo',image:'data',alt:'alt'},{kind:'text',text:'Same'}]};
assert(!window.creationImageContentPreserved(repeated,free));
assert(window.creationImageContentPreserved(repeated,{...free,elements:[...free.elements,{kind:'text',text:'Same'}]}));
assert(!window.creationImageContentPreserved(repeated,{...free,elements:[...free.elements,{kind:'text',text:'Same',hidden:true}]}));
assert(!window.creationImageContentPreserved(repeated,{...free,elements:[...free.elements,{kind:'text',text:'Same',opacity:0}]}));
console.log('PASS: image layout recovery, empty option list, and duplicate-field preservation');
"""
subprocess.run(['node','-e',checks+code+tests],check=True)
