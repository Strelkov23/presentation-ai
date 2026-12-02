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
const build=auto.slice(auto.indexOf('function wrappedCardBoxes('),auto.indexOf('function fits('));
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
const annual=infoOf('Динамика выпуска','2020: 100 тонн\n2021 г.: 125 тонн\n2023: 80 тонн\n2024: −20 тонн\n2025: 0 тонн\n2026: 50 тонн');
assert.equal(annual.type,'metrics');assert.equal(annual.annual,true);
assert.equal(annual.items.length,6);assert.equal(annual.items[1].label,'2021 г.:');
assert(Math.abs(annual.comparison.zero-20/145)<1e-12);
assert.equal(annual.comparison.bars[4].width,0);
for(const style of ['bars','columns','classic']){
 const annualSource={...source,heading:'Динамика выпуска',body:annual.rows.join('\n')};
 const v=api.build(annualSource,annual,theme,style);
 assert(v);assert(['heading','body','notes','source','kicker'].every(k=>v[k]===annualSource[k]));
 for(const item of annual.items){
  const values=v.elements.filter(e=>e.kind==='text').map(e=>e.text);
  assert(values.includes(item.label+' '+item.value)||values.includes(item.label)&&values.includes(item.value));
 }
}
for(const [heading,body] of [
 ['Показатели','2020: 100 кг\n2021: 120 кг'],
 ['Динамика','2021: 120 кг\n2020: 100 кг'],
 ['Динамика','2020: 100 кг\n2020 г.: 120 кг'],
 ['Динамика','2020: 100 кг\n2021: 120 т'],
 ['Динамика','2020: 0 кг\n2021: 0 кг'],
 ['Динамика','2020: 1 кг\n2021: 100000 кг'],
 ['Динамика','2020: 100 кг\n2021: около 120 кг'],
 ['Динамика','9999: 100 кг\n10000: 120 кг']
])assert(!infoOf(heading,body)?.comparison);
assert.equal(infoOf('Динамика','2020: 12,5 %\n2022: 25 %').comparison.bars[0].width,.5);
const sharesSource={...source,heading:'Структура выпуска',body:'Промышленность: 50 %\nСельское хозяйство: 25 %\nУслуги: 25 %'};
const shares=api.classify(sharesSource);
assert(shares.shares&&shares.comparison.shares);
assert.deepEqual(shares.comparison.bars.map(b=>b.width),[.5,.25,.25]);
const shareDeck=api.build(sharesSource,shares,theme,'bars');
assert(shareDeck);
assert.deepEqual(shareDeck.elements.filter(e=>e.kind==='rect'&&e.color===theme.ac&&e.group).map(e=>e.w),[20,10,10]);
assert(shareDeck.elements.some(e=>e.kind==='text'&&e.text==='100%'));
assert(shareDeck.elements.some(e=>e.kind==='text'&&e.text==='0%'));
assert(['heading','body','notes','source','kicker'].every(k=>shareDeck[k]===sharesSource[k]));
assert(shares.items.every(item=>shareDeck.elements.some(e=>e.text===item.label)&&shareDeck.elements.some(e=>e.text===item.value)));
assert(infoOf('Доли','А: 33,3 %\nБ: 33,3 %\nВ: 33,4 %').shares);
assert(infoOf('Распределение','А: 0 %\nБ: 100 %').shares);
for(const [heading,body] of [
 ['Структура','А: 33,3 %\nБ: 33,3 %\nВ: 33,3 %'],
 ['Структура','А: 40 %\nБ: 50 %'],
 ['Доли','А: 110 %\nБ: −10 %'],
 ['Доли','А: 50 %\nБ: 50 кг'],
 ['Структура','А: 0,1 %\nБ: 99,9 %'],
 ['Показатели','А: 50 %\nБ: 50 %'],
 ['Доли','А: около 50 %\nБ: 50 %']
])assert(!infoOf(heading,body)?.shares);
const sixSource={...source,heading:'Сравнение регионов',body:'А: 12 кг\nБ: 24 кг\nВ: 36 кг\nГ: 48 кг\nД: 60 кг\nЕ: 72 кг'};
const six=api.classify(sixSource);
assert(six.dense&&six.comparison&&six.items.length===6);
assert.equal(six.comparison.bars.at(-1).width,1);
for(const style of ['bars','columns','classic']){
 const out=api.build(sixSource,six,theme,style);
 assert(out&&out.body===sixSource.body);
 assert(six.items.every(item=>out.elements.some(e=>e.text===item.label+' '+item.value)||out.elements.some(e=>e.text===item.label)&&out.elements.some(e=>e.text===item.value)));
}
assert(!infoOf('Сравнение регионов',sixSource.body.replace('72 кг','72 т'))?.comparison);
const mixedSource={...source,heading:'Факторы производства',body:'Короткий тезис\nДлинное объяснение роли ресурсов в хозяйственном процессе\nДругой краткий тезис\nУсловия применения производственных методов и ограничения\nЕщё один тезис'};
const mixed=api.classify(mixedSource);
assert.equal(mixed.type,'cards');
const flowed=api.build(mixedSource,mixed,theme,'flow');
assert(flowed&&flowed.body===mixedSource.body);
const cards=flowed.elements.filter(e=>e.kind==='roundRect');
assert.equal(cards.length,5);
assert(cards[1].w>cards[0].w);
assert(cards.every(e=>e.x>=6&&e.y>=32&&e.x+e.w<=94.000001&&e.y+e.h<=84.000001));
for(let i=0;i<cards.length;i++)for(let j=i+1;j<cards.length;j++){
 const a=cards[i],b=cards[j];
 assert(Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x)<1e-8||Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y)<1e-8);
}
const text=flowed.elements.filter(e=>e.kind==='text'&&mixed.rows.includes(e.text));
assert.deepEqual(text.map(e=>e.text),mixed.rows);
assert.equal(new Set(text.map(e=>e.font)).size,1);
assert(['heading','body','notes','source','kicker'].every(k=>flowed[k]===mixedSource[k]));
console.log('PASS: exact metrics, percentage scale, and content-aware wrapping');
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
