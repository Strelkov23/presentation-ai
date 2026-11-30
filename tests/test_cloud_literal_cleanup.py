"""Literal cleanup must save an inference call without rewriting source facts."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
test=r"""
import assert from 'node:assert/strict';
import {cleanLiteralDefects,diagnoseDeck,reviewTargets} from './deployment/cloudflare/worker.mjs';
const data={topic:'Экономика',required_terms:'',material:'',count:5};
const row='Планирование определяет последовательность действий предприятия';
const body='Управление ресурсами требует согласования задач подразделений';
const mk=(b,more={})=>({heading:'Показатель',body:b,notes:'Пояснение',source:'',...more});
const run=(b,override={})=>{
 const slides=[mk('',{heading:'Обложка'}),mk(b,override),mk('Контроль исполнения помогает обнаружить отклонения от цели',{heading:'Контроль'})];
 const result={slides,report:{...diagnoseDeck(slides,data.required_terms),source_audit:null}};
 return [result,cleanLiteralDefects(data,result)];
};
let [before,after]=run(row+'\n'+row);
assert.equal(after.slides[1].body,row);
assert.equal(before.slides[1].body,row+'\n'+row);
assert.deepEqual(after.report.literal_cleanup,[2]);
assert.equal(reviewTargets(after.slides,after.report).length,0);
assert(after.slides[0]===before.slides[0]&&after.slides[2]===before.slides[2]);
[before,after]=run('Вставьте текст\n'+body);
assert.equal(after.slides[1].body,body);
assert.equal(after.report.content_defects.filler_rows.length,0);
for(const value of ['Вставьте текст',row+' 10%\n'+row+' 10%',row+' | значение\n'+row+' | значение',row+'\n---\n'+row,row+' → результат\n'+row+' → результат',row+'\n'+row.toLowerCase(),row+'\n'+row+'.']){
 [before,after]=run(value);assert.equal(before,after);
}
[before,after]=run('Вставьте текст\n'+body,{source:'Материал пользователя: «Вставьте текст»'});
assert.equal(before,after);
[before,after]=run(row+'\n'+row,{notes:'Дословные заметки',source:'Материал пользователя: «'+row+'»'});
assert(after.slides[1].notes===before.slides[1].notes&&after.slides[1].source===before.slides[1].source);
console.log('PASS: literal cleanup, conservative review avoidance, source integrity');
"""
subprocess.run(['node','--input-type=module','-e',test],cwd=ROOT,check=True)
