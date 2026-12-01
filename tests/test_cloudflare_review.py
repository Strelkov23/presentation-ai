"""Conditional cloud correction, independent quota and conservative acceptance."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
import assert from 'node:assert/strict';
import worker,{DailyQuota,diagnoseDeck,reviewTargets,acceptReview,checkedOutput,verifiedQuote,sourceAudit,genreGuidance,materialAnchors,modelRequest,cleanLiteralDefects} from './deployment/cloudflare/worker.mjs';
import {webcrypto} from 'node:crypto';
if(!globalThis.crypto)globalThis.crypto=webcrypto;
const data={topic:'Экономика',count:5,required_terms:'межотраслевой баланс\nточность',material:'Выпуск 120 тонн.',genre:'research'};
const original={slides:[
 {heading:'Экономика',body:'',notes:'',quote:''},
 {heading:'Производство',body:'Выпуск 120 тонн.\nДобавить данные',notes:'Межотраслевой баланс согласует ресурсы.',quote:'Выпуск 120 тонн.'},
 {heading:'Качество расчётов',body:'Точность зависит от качества исходной информации.',notes:'',quote:''},
 {heading:'Согласование',body:'Сопоставление ресурсов позволяет выявить несогласованные решения.',notes:'',quote:''},
 {heading:'Результаты анализа',body:'Сопоставление ресурсов позволяет выявить несогласованные решения.',notes:'',quote:''}
]};
const result=checkedOutput('generate',data,{response:{slides:original.slides.map((s,i)=>i===4?{...s,body:s.body+'\nРезультаты требуют проверки.'}:s)}});
assert.deepEqual(result.report.term_coverage.visible,['точность']);
assert.deepEqual(result.report.term_coverage.notes_only,['межотраслевой баланс']);
assert.deepEqual(result.report.content_defects.filler_rows,[2]);
assert.deepEqual(result.report.content_defects.repeated_theses,[5]);
// Regex metacharacters must be interpreted literally, not as syntax.
const literal=diagnoseDeck([
 {heading:'Тема',body:'',notes:''},
 {heading:'Технологии',body:'C++ и C#; формула (A+B), значение 3.14; цена $5.',notes:'Сценарий [A] и A*B.'}
],'C++\n(A+B)\n3.14\n$5\n[A]\nA*B\n3.15\nA+B+C');
assert.deepEqual(literal.term_coverage.visible,['C++','(A+B)','3.14','$5']);
assert.deepEqual(literal.term_coverage.notes_only,['[A]','A*B']);
assert.deepEqual(literal.term_coverage.absent,['3.15','A+B+C']);
// Distinguish near-duplicate long theses from similar statements with different numbers.
const sample=[
 {heading:'Тема',body:'',notes:''},
 {heading:'Ресурсы',body:'Производственное планирование согласует доступные ресурсы предприятия с потребностями подразделений и производственными задачами.',notes:''},
 {heading:'Координация',body:'Производственное планирование согласует ресурсы предприятия с потребностями подразделений и производственными задачами.',notes:''},
 {heading:'Показатели А',body:'Годовой выпуск продукции предприятия достиг 120 тонн при стабильном уровне загрузки оборудования.',notes:''},
 {heading:'Показатели Б',body:'Годовой выпуск продукции предприятия достиг 150 тонн при стабильном уровне загрузки оборудования.',notes:''},
 {heading:'Выводы',body:'Выводы.',notes:''}
].map(s=>({...s,source:''}));
const quality=diagnoseDeck(sample);
assert.deepEqual(quality.content_defects.similar_theses,[3]);
assert.deepEqual(quality.content_defects.title_only,[6]);
assert.deepEqual(reviewTargets(sample,quality).map(t=>t.id),[3,6]);
const sampleTargets=reviewTargets(sample,quality);
const fixed=acceptReview({required_terms:''},sample,sampleTargets,{response:{revisions:[
 {id:3,body:'Координация подразделений помогает выявить несовместимые решения.'},
 {id:6,body:'При выборе плана необходимо учитывать ограничения производственных мощностей.'}
]}});
assert(fixed);
assert.deepEqual(fixed.report.content_defects.similar_theses,[]);
assert.deepEqual(fixed.report.content_defects.title_only,[]);
// File and page labels are not evidence; quotations may not cross boundaries.
const marked='[Источник: Отчёт 2025 года]\n[Страница 7]\nВыпуск 120 тонн.\n[Страница 9]\nЗатраты 45 рублей.';
assert.equal(verifiedQuote(marked,'Выпуск 120 тонн.'),'Выпуск 120 тонн.');
assert.equal(verifiedQuote(marked,'Источник: Отчёт 2025 года'),'');
assert.equal(verifiedQuote(marked,'тонн.\n[Страница 9]\nЗатраты'),'');
const audit=sourceAudit([
 {heading:'Тема',body:'',notes:''},
 {heading:'Выпуск',body:'Выпуск 120 тонн.',notes:'Затраты 45 рублей.',source:'Материал пользователя: «Выпуск 120 тонн.»'},
 {heading:'Итог',body:'Выпуск 150 тонн.',notes:'Показатель 99%',source:'Материал пользователя: «Источник: Отчёт 2025 года»'},
 {heading:'Показатели',body:'2025 год; 7; 9',notes:'',source:''}
],marked);
assert.deepEqual(audit.supported_slides,[2]);
assert.deepEqual(audit.without_quote,[3,4]);
assert.deepEqual(audit.visible_unmatched,[3,4]);
assert.deepEqual(audit.notes_unmatched,[3]);
assert.equal(sourceAudit(result.slides,''),null);
assert.deepEqual(result.report.source_audit.supported_slides,[2]);
// Genre-specific instructions and navigation across the full original material.
const genres=['auto','overview','learning','story','creative','tutorial','product','report','research'];
assert.equal(new Set(genres.map(genreGuidance)).size,9);
const anchorRows=Array.from({length:12},(_,i)=>
 'Раздел '+(i+1)+' содержит описание производственного процесса и конкретные условия его реализации.');
const anchorMaterial=anchorRows.slice(0,6).join('\n')+'\n[Страница 7]\n'+anchorRows.slice(6).join('\n');
const anchorData={...data,material:anchorMaterial,topic:'Производственный процесс'};
const anchors=materialAnchors(anchorData);
assert.equal(anchors.length,4);
assert(anchors.every(a=>anchorMaterial.includes(a)));
assert(anchors.some(a=>anchorRows.slice(9).includes(a)));
assert(!anchors.some(a=>a.includes('[Страница')));
assert.deepEqual(materialAnchors(anchorData),anchors);
const decimal='Показатель выпуска составил 12,5 тонн за отчётный период предприятия.';
assert.deepEqual(materialAnchors({...data,material:decimal}),[decimal]);
const table='Предприятие | 120 тонн | Производственный результат за отчётный период';
assert.deepEqual(materialAnchors({...data,material:table}),[table]);
assert.deepEqual(materialAnchors({...data,material:''}),[]);
const separated='Исходное утверждение о результатах исследования.\n[Пропуск: часть документа]\nЗаключение требует независимой проверки результатов.';
assert(!verifiedQuote(separated,'[Пропуск: часть документа]'));
assert(!verifiedQuote(separated,'исследования.\n[Пропуск: часть документа]\nЗаключение'));
assert(verifiedQuote(separated,'Заключение требует независимой проверки результатов.'));
assert(materialAnchors({...data,material:separated}).every(v=>!v.includes('Пропуск')));

for(const genre of genres){
 const request=modelRequest('generate',{...anchorData,genre});
 const body=JSON.parse(request.messages[1].content);
 assert.equal(body.material,anchorMaterial);
 assert.deepEqual(body.material_anchors,anchors);
 assert(request.messages[0].content.includes(genreGuidance(genre)));
 assert.equal(request.response_format.json_schema.properties.slides.minItems,5);
 assert.equal(request.response_format.json_schema.properties.slides.maxItems,5);
}
const scientificPrompt=modelRequest('generate',{...anchorData,genre:'research'}).messages[0].content;
assert(scientificPrompt.includes('Результаты исследования'));
assert(scientificPrompt.includes('Не придумывай метод, результаты или ограничения'));
assert(scientificPrompt.includes('при недостатке сведений используй обычные тезисы'));
const chat=modelRequest('chat',{question:'Вопрос',context:'',history:[]});
assert(!Object.hasOwn(JSON.parse(chat.messages[1].content),'material_anchors'));
// A required concept should not consume multiple review slots. Exact note
// matches outrank partial word overlap, including short technical terms.
const concepts=[
 {heading:'Тема',body:'',notes:''},
 {heading:'Экономика',body:'Межотраслевой подход применяется при расчётах.',notes:''},
 {heading:'Метод',body:'Сопоставление ресурсов позволяет построить расчёт.',notes:'Межотраслевой баланс; ВВП и C++.'},
 {heading:'Ограничения',body:'Методология требует согласования показателей.',notes:'Дефлятор ВВП'},
 {heading:'Вывод',body:'Результат зависит от исходных предпосылок.',notes:'Дефлятор ВВП'}
];
const conceptTargets=reviewTargets(concepts,diagnoseDeck(concepts,'межотраслевой баланс\nВВП\nC++\nДефлятор ВВП'));
assert.deepEqual(conceptTargets.map(t=>t.id),[3,4]);
assert.deepEqual(conceptTargets[0].terms,['межотраслевой баланс','ВВП','C++']);
assert.deepEqual(conceptTargets[1].terms,['Дефлятор ВВП']);
assert.equal(new Set(conceptTargets.flatMap(t=>t.terms)).size,4);
const targets=reviewTargets(result.slides,result.report);
assert.deepEqual(targets.map(t=>t.id),[2,5]);
const good={response:{revisions:[
 {id:2,body:'Выпуск 120 тонн.\nМежотраслевой баланс согласует ресурсы.'},
 {id:5,body:'Результаты требуют проверки.'}
]}};
const better=acceptReview(data,result.slides,targets,good);
assert(better);assert.deepEqual(better.report.term_coverage.visible,['межотраслевой баланс','точность']);
assert.equal(better.slides[1].source,result.slides[1].source);
assert.equal(better.slides[1].heading,result.slides[1].heading);
assert.deepEqual(better.report.content_defects.filler_rows,[]);
assert.deepEqual(better.report.content_defects.repeated_theses,[]);
assert.throws(()=>acceptReview(data,result.slides,targets,{response:{revisions:[{id:2,body:'Выпуск 999 тонн.'},good.response.revisions[1]]}}));
assert.throws(()=>acceptReview(data,result.slides,targets,{response:{revisions:[{id:2,body:'Произведено 120 тонн.'},good.response.revisions[1]]}}));
const unchanged={response:{revisions:targets.map(t=>({id:t.id,body:result.slides[t.id-1].body}))}};
assert.equal(acceptReview(data,result.slides,targets,unchanged),null);
const origin='https://presentation-ai-pilot.example.workers.dev',password='private-test-password-123456789';
const headers={Authorization:'Basic '+btoa('pilot:'+password),Origin:origin,'Content-Type':'application/json'};
async function run(limit,failReview=false){
 let calls=0;const memory=new Map(),counter=new DailyQuota({storage:{transaction:async fn=>fn({get:async k=>memory.get(k),put:async(k,v)=>memory.set(k,v)})}});
 const env={PILOT_PASSWORD:password,PUBLIC_ORIGIN:origin,DAILY_CALLS:String(limit),ASSETS:{},
  QUOTA:{idFromName:n=>n,get:n=>({fetch:(url,opts)=>counter.fetch(new Request(url,opts))})},
  AI:{run:async(model,p)=>{calls++;if(calls===1)return {response:{slides:original.slides.map((s,i)=>i===4?{...s,body:s.body+'\nРезультаты требуют проверки.'}:s)}};if(failReview)throw Error('upstream');return good}}
 };
 const res=await worker.fetch(new Request(origin+'/api/public/generate',{method:'POST',headers,body:JSON.stringify(data)}),env);
 assert.equal(res.status,200);return {calls,result:await res.json(),used:memory.get('daily').used};
}
const cleaned=cleanLiteralDefects(data,result);
const one=await run(1);assert.equal(one.calls,1);assert.equal(one.result.report.review_status,'quota_exhausted');assert.deepEqual(one.result.slides,cleaned.slides);
const two=await run(2);assert.equal(two.calls,2);assert.equal(two.used,2);assert.equal(two.result.report.review_status,'improved');
const failed=await run(2,true);assert.equal(failed.result.report.review_status,'rejected');assert.deepEqual(failed.result.slides,cleaned.slides);
console.log('PASS: bounded conditional review, no quota bypass, preserved original on failure, verified observable improvements');
"""
subprocess.run(['node','--input-type=module','-e',script],cwd=ROOT,check=True)
