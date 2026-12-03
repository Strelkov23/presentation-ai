"""Illustration planning and layout ranking without image downloads."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
const assert=require('node:assert/strict');
const fs=require('node:fs');
const s=fs.readFileSync('creationimages.js','utf8');
const planning=s.slice(s.indexOf('function eligible(s)'),s.indexOf('// Reserve a shared asset'));
const layout=s.slice(s.indexOf('function recommendImageLayout('),s.indexOf('window.recommendCreationImageLayout='));
const window={rhetoricalRole:s=>s.heading==='Сравнение моделей'?'comparison':'',
 explanationPattern:s=>s.heading==='Механизм работы'?{role:'mechanism'}:null,
 classifyAutoVisual:s=>({'Хронология':'timeline','Структура отрасли':'structure','Динамика выпуска':'metrics','Обычные тезисы':'cards'})[s.heading]};
const design=fs.readFileSync('design.js','utf8');
const classifier=design.slice(design.indexOf('function structuredEditorialPattern('),design.indexOf('window.structuredEditorialPattern='));
window.structuredEditorialPattern=new Function('lines',classifier+';return structuredEditorialPattern;')(v=>v.split('\n').filter(x=>x.trim()));
const imageFit=(data,x,y,w,h)=>{const ratio=data==='wide'?2:.5;const W=Math.min(w,h*ratio);return {w:W,h:W/ratio}};
const api=new Function('window','lines','imageFit',planning+layout+
 ';return {illustrationEligible,planIllustrationOrder,recommendImageLayout};')(
 window,v=>v.split('\n').filter(x=>x.trim()),imageFit);
const slide=(heading,body)=>({layout:'body',heading,body});
const entries=Array.from({length:12},(_,i)=>({i:i+1,s:slide('Предмет '+i,'Описание процесса.')}));
const original=JSON.stringify(entries);
const order=api.planIllustrationOrder(entries,3,'spread');
assert.deepEqual(order.slice(0,3).map(e=>e.i),[2,6,10]);
assert.equal(new Set(order.map(e=>e.i)).size,entries.length);
assert.equal(api.planIllustrationOrder(entries,3,'spread',e=>e.i===4?{choice:{match:{n:30}}}:null)[0].i,4);
assert.deepEqual(api.planIllustrationOrder(entries,3,'sequential'),entries);
assert.equal(JSON.stringify(entries),original);
assert(api.illustrationEligible(slide('Производство','Описание оборудования.')));
for(const [heading,body] of [
 ['Выводы','Результат.'],['Источники','Исходный отчёт.'],
 ['Показатели','Выпуск: 120 тонн\nЗатраты: 45 руб.'],
 ['Процесс','1. Первый этап\n2. Второй этап'],
 ['Схема','А → Б'],['Таблица','А | 120\nБ | 150'],
 ['Сравнение моделей','Модель А\nМодель Б'],
 ['Механизм работы','Вход: сырьё\nПроцесс: обработка\nВыход: товар'],
 ['Хронология','2020 — начало\n2022 — завершение'],
 ['Структура отрасли','Поставщики\nПроизводители'],
 ['Динамика выпуска','2020: 100 тонн\n2021: 200 тонн']
])assert(!api.illustrationEligible(slide(heading,body)),heading);
assert(api.illustrationEligible(slide('Обычные тезисы','Первый тезис\nВторой тезис')));
for(const [heading,body,role] of [
 ['Гипотеза','Гипотеза: рост выпуска.\nКритерий проверки: отчёты.\nЧто опровергнет гипотезу: снижение выпуска.','hypothesis'],
 ['Паспорт показателя','Определение: выпуск.\nЕдиница: тонны.\nМетодика: учёт изделий.','indicator'],
 ['Паспорт проекта','Цель: улучшение.\nСрок: месяц.\nРезультат: отчёт.','projectbrief']
]){
 const s=slide(heading,body);
 assert.equal(window.structuredEditorialPattern(s)?.role,role);
 assert(!api.illustrationEligible(s),heading);
}
assert(api.illustrationEligible(slide('Паспорт проекта','Общее описание проекта.')));
assert.equal(window.structuredEditorialPattern(slide('Паспорт проекта','Цель: улучшение.\nЦель: отчёт.\nРезультат: доклад.')),null);

assert(window.creationIllustrationProtected(slide('Хронология','2020 — начало\n2022 — завершение')));
const src={heading:'Тема',body:'Описание',image:'wide'};
const opt=(label,font,w,h)=>({label,slide:{layout:'free',elements:[
 {kind:'text',text:src.heading,font:32},{kind:'text',text:src.body,font},{kind:'photo',w,h}]}});
const opts=[opt('По пропорциям · фото над текстом',18,84,38),
 opt('По пропорциям · фото слева',28,40,65),
 {label:'Исходная композиция',slide:{layout:'image'}}];
assert.equal(api.recommendImageLayout(src,opts,0),1);
assert.equal(api.recommendImageLayout(src,[],0),-1);
assert.equal(api.recommendImageLayout(src,[opts[2]],0),0);
assert.equal(opts[0].slide.elements[1].font,18);
const noCaption={...src,body:''};
const native={label:'По пропорциям · фото над текстом',slide:{layout:'free',elements:[{kind:'text',text:src.heading,font:32},{kind:'photo',w:84,h:44}]}};
assert.equal(api.recommendImageLayout(noCaption,[opts[2],native],0),1);
assert.equal(api.recommendImageLayout(src,[opts[2],native],0),0);
const tiny={...native,slide:{...native.slide,elements:[native.slide.elements[0],{kind:'photo',w:0,h:44}]}};
assert.equal(api.recommendImageLayout(noCaption,[opts[2],tiny],0),0);
console.log('PASS: protected slide roles, interior distribution, confidence and readability ranking');
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
