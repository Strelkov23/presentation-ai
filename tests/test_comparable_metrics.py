"""Exact numeric comparisons retain source values and never mix units."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
const assert=require('node:assert/strict');
const fs=require('node:fs');
const app=fs.readFileSync('app.js','utf8');
const auto=fs.readFileSync('autovisual.js','utf8');
const num=app.slice(app.indexOf('function chartNumber('),app.indexOf('const chartData'));
const pure=auto.slice(auto.indexOf('function labelledRows('),auto.indexOf('window.classifyAutoVisual='));
const build=auto.slice(auto.indexOf('function build('),auto.indexOf('function fits('));
const api=new Function('lines','themeContrast','contrast','mix','exportTextSize','validElements',
 num+pure+build+';return {classify,build};')(
 v=>v.split('\n').map(v=>v.trim()).filter(Boolean),()=>8,()=>8,()=> '#dddddd',
 (v,w,h,font)=>font,v=>v);
const source={layout:'body',heading:'Сравнение выпуска',body:'А: 120 кг\nБ: 60 кг',
 kicker:'Показатели',source:'Отчёт',notes:'Исходные заметки'};
const theme={bg:'#ffffff',fg:'#111111',ac:'#335577',font:'Arial'};
const info=api.classify(source);
assert.equal(info.comparison.bars[0].width,1);
assert.equal(info.comparison.bars[1].width,.5);
const next=api.build(source,info,theme,'bars');
assert.equal(next.layout,'free');
assert(['heading','body','notes','source','kicker'].every(k=>next[k]===source[k]));
assert(['А:','120 кг','Б:','60 кг'].every(v=>next.elements.some(e=>e.kind==='text'&&e.text===v)));
const bars=next.elements.filter(e=>e.kind==='rect'&&e.color===theme.ac&&e.group);
assert.deepEqual(bars.map(e=>e.w),[40,20]);
const infoOf=(heading,body)=>api.classify({...source,heading,body});
const signed=infoOf('Динамика','А: −10 %\nБ: 20 %').comparison;
assert(Math.abs(signed.zero-1/3)<1e-12);
assert.equal(signed.bars[0].start,0);
assert(!infoOf('Сравнение','А: 120 кг\nБ: 60 т').comparison);
assert(!infoOf('Сравнение','А: 120 млн руб.\nБ: 60 млрд руб.').comparison);
assert(!infoOf('Показатели','А: 120 кг\nБ: 60 кг').comparison);
assert(!infoOf('Сравнение','А: 0 кг\nБ: 0 кг').comparison);
assert(!infoOf('Сравнение','А: 1 кг\nБ: 10000 кг').comparison);
assert.equal(infoOf('Сравнение','А: 12,5 кг\nБ: 25 кг').comparison.bars[0].width,.5);
console.log('PASS: exact proportional bars, zero baseline, literal labels, safe fallback');
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
