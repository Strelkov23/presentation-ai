"""Verify native branch connector geometry and graph-preserving fallback."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
src=(root/'diagrams.js').read_text(encoding='utf-8')
code=src[src.index('function branchLayout('):src.index('function fits(')]
setup=r"""
const assert=require('node:assert/strict');
const contrast=()=>10,mix=()=> '#e6e6e6',themeContrast=()=>10,exportTextSize=(v,w,h,p)=>p;
const blank=()=>({layout:'body',kicker:'',heading:'Новый слайд',body:'',source:'',notes:''});
const validElements=a=>a;
const chainOrder=()=>null;
let accepted=true;
const fits=()=>true;
const window={isSafeVisualTransformation:()=>accepted};
"""
tests=r"""
const relations=[
 {from:'А',to:'Б',label:'управляет'},
 {from:'А',to:'В',label:'снабжает'},
 {from:'Б',to:'Г',label:'учит'},
 {from:'Б',to:'Д',label:'контролирует'}
].map(r=>({...r,quote:r.from+' → '+r.label+' → '+r.to}));
const tree=branchLayout(relations),g=branchGeometry(tree);
assert.equal(g.nodes.length,5);
assert.equal(g.edges.length,2);
assert.equal(g.nodes.find(n=>n.name==='А').h,16);
assert(g.nodes.every(n=>n.h<=22));
for(const edge of g.edges){
 const parent=g.nodes.find(n=>n.name===edge.parent);
 assert.equal(edge.pieces[0].x,parent.x+parent.w);
 const arrows=edge.pieces.filter(p=>p.kind==='rightArrow');
 assert.equal(arrows.length,edge.children.length);
 edge.children.forEach((name,i)=>{
  const child=g.nodes.find(n=>n.name===name),arrow=arrows[i];
  assert.equal(child.parent,edge.parent);
  assert(Math.abs(arrow.x+arrow.w-child.x)<.001);
  assert(Math.abs(arrow.y+arrow.h/2-child.y-child.h/2)<.001);
 });
}
for(const bad of [
 [{from:'A',to:'B'},{from:'C',to:'B'}],
 [{from:'A',to:'B'},{from:'B',to:'A'}],
 [{from:'A',to:'B'},{from:'A',to:'C'},{from:'D',to:'E'}]
])assert.equal(branchLayout(bad),null);
const theme={bg:'#ffffff',fg:'#222222',ac:'#336699',font:'Arial'};
const source={...blank(),heading:'Схема управления',kicker:'Раздел',source:'Источник',body:relations.map(r=>r.quote).join('\n'),notes:'Заметки'};
const slide=build(relations,source,theme,true);
assert.equal(slide.body,source.body);
assert.equal(slide.source,source.source);
assert.equal(slide.notes,source.notes);
assert.equal(slide.elements.filter(e=>e.kind==='rightArrow').length,4);
assert(slide.elements.length<=40);
for(const label of ['А','Б','В','Г','Д',...relations.map(r=>r.label),'Раздел','Источник','Схема управления'])
 assert(slide.elements.some(e=>e.kind==='text'&&e.text===label));
accepted=false;
assert.throws(()=>build(relations,source,theme,true),/без потери текста/);
console.log('PASS: tree geometry and content-preserving diagram construction');
"""
subprocess.run(['node','-e',setup+code+tests],check=True)
