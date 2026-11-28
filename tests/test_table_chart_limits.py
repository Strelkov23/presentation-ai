"""Ensure table-to-chart import preserves values and reports capacity limits."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
source=(root/'datacharts.js').read_text(encoding='utf-8')
checks=r"""
const assert=require('node:assert/strict');
const T=globalThis.TableCharts;
const series=T.parse('[Источник: '+'Д'.repeat(200)+']\n[Лист: Таблица]\nКатегория | Значение\nА | 1 234,5\nБ | −2,5')[0];
const out=T.make(series,0);
assert.equal(out.body,'А | 1 234,5\nБ | −2,5');
assert(out.source.length<=160);
assert(out.source.endsWith('строки 4–5'));
assert(out.notes.includes('Д'.repeat(200)));
assert(out.notes.includes('Категория: Категория'));
for(const patch of [
 {category:'x'.repeat(101)},
 {title:'x'.repeat(181)},
 {points:series.points.map(x=>({...x,raw:'0'.repeat(1000)}))},
 {source:'x'.repeat(10001)}
])assert.throws(()=>T.make({...series,...patch},0),/лимиты/);
console.log('PASS: exact chart import, source provenance and capacity limits');
"""
subprocess.run(['node','-e',source+'\n'+checks],check=True)
