"""Opt-in document persistence: validate snapshots and preserve state on storage failure."""
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
script=r"""
const assert=require('node:assert/strict');
const fs=require('node:fs');
const source=fs.readFileSync('knowledge.js','utf8');
const start=source.indexOf('function createBrowserKnowledge(');
const end=source.indexOf('let documentStorage=',start);
assert(start>=0&&end>start);
const create=new Function(source.slice(start,end)+';return createBrowserKnowledge')();
const memory=new Map();
let denied=false;
const storage={
 getItem:k=>memory.get(k)??null,
 setItem(k,v){if(denied)throw Error('quota');memory.set(k,v)},
 removeItem(k){if(denied)throw Error('denied');memory.delete(k)}
};
const db=create(storage),doc=db.add('Отчёт.txt','Выпуск продукции составил 120 тонн.');
assert.equal(memory.size,0);
assert(db.setRemember(true));
const raw=memory.get(db.storageKey);
assert.equal(JSON.parse(raw).documents[0].parts,undefined);
assert.equal(create(storage).search({query:'выпуск'})[0].doc_id,doc.id);
denied=true;
assert.throws(()=>db.add('Другой.txt','Новый материал о затратах.'));
assert.throws(()=>db.remove(doc.id));
assert.throws(()=>db.setRemember(false));
assert.throws(()=>db.eraseAll());
assert.equal(db.list().length,1);
assert.equal(db.state().remembered,true);
assert.equal(memory.get(db.storageKey),raw);
denied=false;
const other=create(storage);
other.add('Другой.txt','Новый материал о затратах.');
assert(db.externalChange().conflict);
assert.equal(db.list().length,0);
assert.equal(create(storage).list().length,2);
assert.throws(()=>db.setRemember(true));
const restored=create(storage);
assert(restored.remove(doc.id));
assert.equal(create(storage).list().length,1);
assert(restored.setRemember(false));
assert.equal(memory.size,0);
assert.equal(restored.list().length,1);
restored.setRemember(true);
restored.eraseAll();
assert.equal(memory.size,0);
assert.equal(restored.list().length,0);
memory.set(db.storageKey,'bad json');
const corrupt=create(storage);
assert(corrupt.state().conflict);
assert.equal(corrupt.list().length,0);
assert.throws(()=>corrupt.setRemember(true));
corrupt.eraseAll();
assert(!corrupt.state().conflict);
assert.equal(memory.size,0);
console.log('PASS: opt-in persistence, failed writes, conflict handling, validated restore and erase');
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
