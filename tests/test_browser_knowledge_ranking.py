"""Deterministic lexical retrieval ranking using production browser code."""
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
const distant=db.add('Первый.txt','Баланс предприятия требует анализа различных условий и показателей. Затем рассматривается межотраслевой подход.');
const direct=db.add('Второй.txt','Межотраслевой баланс отражает взаимосвязи отраслей.');
const common=db.add('Третий.txt','Баланс предприятия нужен для отчёта.');
const results=db.search({query:'межотраслевой баланс'});
assert.equal(results[0].doc_id,direct.id);
assert.equal(results[0].exact_terms,2);
assert.equal(db.search({query:'Что такое межотраслевой баланс?'})[0].doc_id,direct.id);
assert.equal(db.search({query:'баланс',doc_ids:[common.id]}).length,1);
assert.equal(db.search({query:'межотраслевого',expanded:true}).length,2);
assert.equal(db.search({query:'межотраслевого',expanded:false}).length,0);
assert.deepEqual(db.search({query:'межотраслевой баланс'}),results);
assert.throws(()=>db.search({query:'баланс',doc_ids:'wrong'}));
const rare=create();
rare.add('1','Баланс производства описывает распределение ресурсов.');
rare.add('2','Баланс предприятия составляется для отчёта.');
rare.add('3','Баланс отрасли отражает выпуск и потребление.');
const rareDoc=rare.add('4','Дефлятор используется для сравнения показателей.');
assert.equal(rare.search({query:'баланс дефлятор'})[0].doc_id,rareDoc.id);
const scoped=db.search({query:'межотраслевой баланс',doc_ids:[distant.id]});
assert.equal(scoped[0].doc_id,distant.id);
assert(db.remove(direct.id));
assert(!db.search({query:'межотраслевой баланс'}).some(x=>x.doc_id===direct.id));
console.log('PASS: phrase, proximity, rare terms, scope, approximate forms and deterministic retrieval');
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
