"""Quantitative visual rhythm: same data, two proportional layouts."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'autovisual.js').read_text(encoding='utf-8')
app=(ROOT/'app.js').read_text(encoding='utf-8')
num=app[app.index('function chartNumber('):app.index('const chartData')]
pure=src[src.index('function labelledRows('):src.index('window.classifyAutoVisual=')]
build=src[src.index('function build('):src.index('function fits(')]
ranking=src[src.index('function visualStyleChoices('):src.index('function visualOptions(')]
setup=r"""
const assert=require('node:assert/strict');
const lines=v=>v.split('\n').map(x=>x.trim()).filter(Boolean);
const themeContrast=()=>8,contrast=()=>8,mix=()=> '#dddddd';
const exportTextSize=(v,w,h,f)=>f,validElements=a=>a;
"""
tests=r"""
const t={bg:'#ffffff',fg:'#111111',ac:'#335577',font:'Arial'};
const source={layout:'body',heading:'Сравнение',source:'Документ',notes:'Заметки',kicker:'Раздел'};
for(const values of [[-10,20],[10,20],[-10,-20],[0,20],[-10,0,20,40]]){
 const v={...source,body:values.map((n,i)=>'Вариант '+i+': '+n+' кг').join('\n')},info=classify(v);
 const next=build(v,info,t,'columns');
 assert(next&&next.elements.length<=40);
 assert(next.elements.every(e=>e.x>=0&&e.y>=0&&e.w>=.2&&e.h>=.2&&e.x+e.w<=100.001&&e.y+e.h<=100.001));
 assert(['heading','body','notes','source','kicker'].every(k=>next[k]===v[k]));
 const bars=next.elements.filter(e=>e.kind==='rect'&&e.color===t.ac&&e.group),zero=43+30*(1-info.comparison.zero);
 assert.equal(bars.length,values.filter(n=>n!==0).length);
 let k=0;
 values.forEach((n,i)=>{if(!n)return;const b=bars[k++];assert(Math.abs(b.h-info.comparison.bars[i].width*30)<1e-10);assert(Math.abs((n>0?b.y+b.h:b.y)-zero)<1e-10)});
 for(const rhythm of ['calm','balanced','varied']){
  const order=autoVisualStyleOrder(info,new Map([['metrics:bars',4],['metrics:columns',3]]),'metrics:bars',rhythm).map(v=>v[0]);
  assert(order.slice(0,2).every(x=>['bars','columns'].includes(x)));
  if(rhythm!=='calm')assert.equal(order[0],'columns');
 }
}
assert.equal(classify({...source,body:'Критерий | А | Б\nЦена | 1 | 2\nСрок | 2 | 3'}).type,'matrix');
console.log('PASS: quantitative priority, signed columns and zero baseline');
"""
subprocess.run(['node','-e',setup+num+pure+build+ranking+tests],cwd=ROOT,check=True)
