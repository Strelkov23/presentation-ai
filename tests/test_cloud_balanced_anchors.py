"""Balanced source anchor coverage without inventing or truncating evidence."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
test=r"""
import assert from 'node:assert/strict';
import {materialAnchors,modelRequest,titleOnlyGuidance,checkedOutput,payload,providerFormatFailure} from './deployment/cloudflare/worker.mjs';
const base={topic:'Производственный процесс',count:5,task:'',required_terms:'',genre:'research'};
const short='Заключительный раздел фиксирует ограничения метода и перспективы его применения.';
const mid='Отдельный источник описывает условия сопоставления результатов исследования.';
let material=Array.from({length:60},(_,i)=>'Производственный процесс '+i+' требует согласования ресурсов и календарного графика.').join('\n')+'\n[Источник: Второй]\n'+mid+'\n[Источник: Третий]\n'+short;
let r=materialAnchors({...base,material});
assert.equal(r.length,4);assert(r.includes(mid)&&r.includes(short));assert.equal(r.at(-1),short);
assert(r.every(x=>material.includes(x)));
assert.deepEqual(materialAnchors({...base,material}),r);
const many=Array.from({length:9},(_,i)=>'Положение '+(i+1)+' описывает механизм реализации и ограничения метода.');
material=many.map((x,i)=>'[Страница '+(i+1)+']\n'+x).join('\n');
r=materialAnchors({...base,material});
assert.equal(r.length,4);assert.equal(r[0],many[0]);assert.equal(r.at(-1),many.at(-1));
assert.equal(new Set(r).size,4);
assert(r.every(x=>material.includes(x)&&!x.includes('[Страница')));
for(const line of [
 'Показатель выпуска составил 12,5 тонн за отчётный период предприятия.',
 'Предприятие | 120 тонн | Производственный результат за отчётный период',
 'Объём выпуска составил 15 млн. рублей за отчётный период.',
 'А. С. Петров описал метод сравнения производственных показателей.',
 'Система использует версию 2.0 для обмена данными между подразделениями.'
])assert.deepEqual(materialAnchors({...base,material:line}),[line]);
const line='Метод позволяет сравнить показатели работы предприятия. Результаты представлены в итоговом аналитическом разделе.';
assert.deepEqual(materialAnchors({...base,material:line}),['Метод позволяет сравнить показатели работы предприятия.','Результаты представлены в итоговом аналитическом разделе.']);
assert.deepEqual(materialAnchors({...base,material:''}),[]);
const request=JSON.parse(modelRequest('generate',{...base,material}).messages[1].content);
assert.equal(request.material,material);assert.deepEqual(request.material_anchors,r);
// With one anchor, an explicit results section can beat a generic
// introduction with the same lexical relevance. Non-research mode is stable.
const intro='Производственный процесс требует согласования ресурсов и календарного графика.';
const result='Производственный процесс в эксперименте показал различия между группами наблюдения.';
const refs='Производственный процесс рассмотрен в сборнике статей научной конференции.';
const sections='## Введение\n'+intro+'\n2. Результаты исследования\n'+result+'\nСписок литературы\n'+refs;
assert.deepEqual(materialAnchors({...base,count:2,material:sections}),[result]);
assert.deepEqual(materialAnchors({...base,count:2,genre:'overview',material:sections}),[intro]);
assert.deepEqual(materialAnchors({...base,count:5,material:sections}),[intro,result,refs]);
const plain='Результаты исследования показали различия в работе предприятий за отчётный период.';
assert.deepEqual(materialAnchors({...base,material:plain}),[plain]);
const bounded='Результаты\n'+result+'\n[Источник: Другой]\n'+intro;
assert.deepEqual(materialAnchors({...base,count:3,material:bounded}),[result,intro]);
const study=modelRequest('generate',{...base,material:sections}).messages[0].content;
for(const phrase of ['наблюдаемые результаты','целевые показатели','базу сравнения','Не превращай корреляцию в причинную связь'])assert(study.includes(phrase));
assert(!modelRequest('generate',{...base,genre:'story',material:sections}).messages[0].content.includes('Не превращай корреляцию в причинную связь'));
const only={...base,genre:'auto',topic:'Сравнение моделей планирования',material:'',task:''};
assert(titleOnlyGuidance(only).includes('общим критериям'));
assert(titleOnlyGuidance({...only,topic:'Как работает межотраслевой баланс'}).includes('состав, принцип действия'));
assert(titleOnlyGuidance({...only,topic:'Как составить баланс'}).includes('последовательность действий'));
assert(titleOnlyGuidance({...only,topic:'История Госплана'}).includes('ключевые этапы'));
assert(titleOnlyGuidance({...only,topic:'Госплан'}).includes('предметно уместную'));
assert(!titleOnlyGuidance({...only,genre:'creative'}).includes('общим критериям'));
assert.equal(titleOnlyGuidance({...only,material:'Отчёт'}),'');
assert.equal(titleOnlyGuidance({...only,task:'Подробный план'}),'');
for(const count of [5,10,15,20]){
 const req=modelRequest('generate',{...only,count});
 assert(req.messages[0].content.includes(titleOnlyGuidance({...only,count})));
 assert(req.messages[0].content.includes('вместо вымышленных значений'));
 assert.equal(req.response_format.json_schema.properties.slides.minItems,count);
 assert.equal(JSON.parse(req.messages[1].content).topic,only.topic);
 assert.equal(JSON.parse(req.messages[1].content).genre,'auto');
 const fields=req.response_format.json_schema.properties.slides.items;
 assert.deepEqual(fields.required,['heading','body','notes']);
 assert(!Object.hasOwn(fields.properties,'quote'));
 assert(req.messages[0].content.includes('Не добавляй поле quote'));
 const grounded=modelRequest('generate',{...only,count,material:'Исходный материал.'});
 assert(grounded.response_format.json_schema.properties.slides.items.required.includes('quote'));
 assert(grounded.messages[0].content.includes('точная буквальная цитата'));
 const deck=checkedOutput('generate',payload('generate',{topic:only.topic,count}),{response:{slides:Array.from({length:count},(_,i)=>({heading:'Тема '+i,body:i?'Самостоятельный тезис '+i:'',notes:''}))}});
 assert.equal(deck.slides.length,count);assert(deck.slides.every(s=>s.source===''));
}
assert(providerFormatFailure(Error("JSON Mode couldn't be met")));
assert(providerFormatFailure(Error("400: JSON Mode couldn’t be met")));
assert(!providerFormatFailure(Error('Upstream timeout')));
assert(!providerFormatFailure(null));
console.log('PASS: balanced source coverage, section-aware research anchors and title-only guidance');
"""
subprocess.run(['node','--input-type=module','-e',test],cwd=ROOT,check=True)
