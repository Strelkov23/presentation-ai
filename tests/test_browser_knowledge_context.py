"""Browser knowledge context and chat: scoped excerpts, limits, literal evidence."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
const assert=require('node:assert/strict');
const fs=require('node:fs');
const source=fs.readFileSync('knowledge.js','utf8');
const factory=source.slice(source.indexOf('function createBrowserKnowledge'),source.indexOf('let documentStorage='));
const insertion=source.slice(source.indexOf('function planSourceInsertion'),source.indexOf('window.knowledgeInsertionPlan'));
const create=new Function(insertion+factory+';return createBrowserKnowledge')();
const db=create();
const row='Объём выпуска составил 12,5 тонн за отчётный период.';
const table='Выпуск | 12,5 тонн | отчётный период предприятия';
const a=db.add('Отчёт.txt','[Страница 7]\n'+row+'\n\n'+table);
const b=db.add('Данные.txt','Выпуск продукции составил 150 тонн.');
const request={query:'выпуск',material:'Мой исходный текст',slide_count:5,expanded:true};
const ctx=db.context(request);
assert(ctx.material.startsWith(request.material+'\n\n'));
assert.equal(new Set(ctx.sources.map(x=>x.doc_id)).size,2);
assert(ctx.sources.length<=3);
assert.equal(ctx.characters,ctx.material.length);
assert.equal(db.context({...request,material:ctx.material}).sources.length,0);
assert.equal(db.context({...request,material:'а'.repeat(19999)}).material.length,19999);
assert.equal(db.context({...request,query:'несуществующий'}).material,request.material);
const quotes=db.excerpts({query:'выпуск',doc_ids:[a.id]});
assert(quotes.some(q=>q.quote===row));
assert(quotes.some(q=>q.quote===table));
assert(quotes.every(q=>q.name==='Отчёт.txt'&&q.location==='[Страница 7]'));
assert(quotes.every(q=>[row,table].includes(q.quote)));
assert.throws(()=>db.excerpts({query:'выпуск',doc_ids:[]}));
assert.throws(()=>db.excerpts({query:'выпуск',doc_ids:['missing']}));
assert(db.remove(a.id));
assert.throws(()=>db.excerpts({query:'выпуск',doc_ids:[a.id]}));
const gap=db.add('Длинная статья.txt','Начало исследования описывает выпуск. \n[Пропуск: часть документа]\nЗаключение исследования требует проверки.');
const hits=db.search({query:'исследования',doc_ids:[gap.id]});
assert.equal(hits.length,2);assert(hits.every(h=>!h.body.includes('Пропуск')));
assert(hits.every(h=>!(h.body.includes('Начало')&&h.body.includes('Заключение'))));
assert.equal(db.search({query:'Пропуск',doc_ids:[gap.id]}).length,0);
console.log('PASS: bounded context, literal scoped excerpts, preserved original material and omitted passage boundaries');
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
