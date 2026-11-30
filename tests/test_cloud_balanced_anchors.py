"""Balanced source anchor coverage without inventing or truncating evidence."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
test=r"""
import assert from 'node:assert/strict';
import {materialAnchors,modelRequest} from './deployment/cloudflare/worker.mjs';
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
console.log('PASS: balanced source coverage, exact fragments, original material preservation');
"""
subprocess.run(['node','--input-type=module','-e',test],cwd=ROOT,check=True)
