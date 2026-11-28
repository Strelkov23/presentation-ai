"""Test the production main photo upload handler with a simulated asynchronous encoder."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
src=(root/'app.js').read_text(encoding='utf-8')
code=src[src.index('function photoPlacement('):src.index("$('clearImage').onclick=")]
setup=r"""
const assert=require('node:assert/strict');
const validImage=v=>v==='data';
const clean=(v,n)=>v.slice(0,n);
const validElements=v=>v;
const input={files:[],value:''};
const $=id=>input;
let project={slides:[{layout:'free',heading:'Доклад',body:'Тезисы',cover:true,elements:[{kind:'text',text:'Доклад'}]}]};
let selected=0,elementIndex=0,elementSlide=null,changes=0,messages=[],queue=[];
const slide=()=>project.slides[selected];
let allowOverlap=false,confirmations=0;
const confirm=()=>{confirmations++;return allowOverlap};
const changed=()=>changes++;
const notice=v=>messages.push(v);
const encodeLocalPhoto=file=>new Promise(resolve=>queue.push(resolve));
"""
tests=r"""
(async()=>{
 const img={data:'data',width:1600,height:900};
 const base=slide(),before=JSON.stringify(base);
 const result=photoInsertion(base,img,'Фото');
 assert.equal(JSON.stringify(base),before);
 assert.equal(result.next.layout,'free');
 assert.equal(result.next.cover,true);
 assert.equal(result.index,1);
 assert.equal(result.next.elements[0],base.elements[0]);
 assert.equal(result.next.elements[1].kind,'photo');
 assert.equal(result.next.elements[1].w,55);
 assert.equal(result.next.elements[1].h,55);
 const ordinary=photoInsertion({...base,layout:'title'},img,'Фото');
 assert.equal(ordinary.next.layout,'image');
 assert.equal(ordinary.next.imageAlt,'Фото');
 assert(!('cover' in ordinary.next));
 assert.equal(ordinary.index,null);
 assert.throws(()=>photoInsertion({...base,elements:Array(40).fill({kind:'text'})},img,'Фото'));
 assert.throws(()=>photoInsertion(base,{...img,width:0},'Фото'));
 assert.throws(()=>photoInsertion(base,{...img,data:'bad'},'Фото'));
 function upload(name){input.files=[{name}];return input.onchange()}
 let older=upload('Старое'),newer=upload('Новое');
 queue.shift()(img);await older;
 assert.equal(changes,0);
 queue.shift()(img);await newer;
 assert.equal(changes,1);
 assert.equal(slide().elements.length,2);
 assert.equal(slide().elements[1].alt,'Новое');
 assert.equal(elementIndex,1);
 assert.equal(elementSlide,base);
 let pending=upload('Устаревшее');
 base.heading='Новый заголовок';
 queue.shift()(img);await pending;
 assert.equal(changes,1);
 assert.equal(slide().elements.length,2);
 assert(messages.at(-1).includes('Слайд изменился'));
 pending=upload('Чужой слайд');
 project.slides.push({layout:'body',heading:'Другой'});
 selected=1;queue.shift()(img);await pending;
 assert.equal(changes,1);
 assert.equal(slide().layout,'body');
 selected=0;base.elements=[{kind:'text',text:'Заголовок',x:0,y:0,w:100,h:100}];
 const fullSnapshot=JSON.stringify(base);
 pending=upload('Перекрытие');queue.shift()(img);await pending;
 assert.equal(confirmations,1);
 assert.equal(JSON.stringify(base),fullSnapshot);
 assert.equal(changes,1);
 allowOverlap=true;pending=upload('Подтверждённое');queue.shift()(img);await pending;
 assert.equal(confirmations,2);
 assert.equal(changes,2);
 assert.equal(base.elements.length,2);
 const left={kind:'text',x:4,y:3,w:48,h:94};
 const area=photoPlacement({elements:[left]},img);
 assert.equal(area.overlap,false);
 assert(area.x>=52);
 assert(area.x+area.w<=100);
 assert.equal(photoPlacement({elements:[{kind:'rect',x:0,y:0,w:100,h:100}]},img).overlap,false);
 assert.equal(photoPlacement({elements:[{kind:'text',x:0,y:0,w:100,h:100,hidden:true}]},img).overlap,false);
 console.log('PASS: photo insertion and stale upload protection');
})().catch(e=>{console.error(e);process.exitCode=1});
"""
subprocess.run(['node','-e',setup+code+tests],check=True)
