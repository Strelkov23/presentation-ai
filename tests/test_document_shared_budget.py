"""Shared source budget preserves short documents, append mode and intact rows."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'documents.js').read_text(encoding='utf-8')
code=src[src.index('function allocateDocumentMaterial('):src.index('window.allocateDocumentMaterial=')]
tests=r"""
const assert=require('node:assert/strict');
const e=(name,text)=>({name,text,warnings:[]});
const long='Содержательный раздел описывает методику исследования и условия применения. '.repeat(400);
let r=allocateDocumentMaterial('',[e('A',long),e('B',long),e('C','Выводы исследования')]);
assert.equal(r.included.length,3);assert(r.value.length<=20000);assert(r.value.includes('Выводы исследования'));
assert(Math.abs(r.included[0].length-r.included[1].length)<100);assert(!r.included[2].shortened);
r=allocateDocumentMaterial('Ручной текст',[e('A',long),e('B',long)],1000);
assert(r.value.startsWith('Ручной текст\n\n'));assert.equal(r.included.length,2);assert(r.value.length<=1000);
r=allocateDocumentMaterial('',[e('A','Критерий | Значение\nВыпуск | 120 тонн\nЦена | 500 рублей')],47);
assert(r.value.endsWith('Критерий | Значение'));assert(!r.value.includes('120'));
r=allocateDocumentMaterial('',[e('A','[Страница 1]\nДанные исследования\n[Страница 2]\nСледующие результаты')],43);
assert(!r.value.endsWith('[Страница 2]'));assert(r.value.length<=43);
r=allocateDocumentMaterial('x'.repeat(100),[e('A','Текст')],100);assert(r.included.length===0&&r.omitted.length===1&&r.value.length===100);
r=allocateDocumentMaterial('',[e('A[1]\n','Текст'),e('B','Короткий текст')],100);
assert(r.included.length===2&&r.value.includes('[Источник: A_1__]'));assert(r.included.every(v=>!v.shortened));
r=allocateDocumentMaterial('',[],100);assert(r.value===''&&r.included.length===0);
const prefix='[Источник: A]\n',row='Выпуск | 120 тонн';
for(const sep of ['\n','\r\n']){
 r=allocateDocumentMaterial('',[e('A',row+sep+'Цена | 500 рублей')],prefix.length+row.length);
 assert.equal(r.value,prefix+row);
}
r=allocateDocumentMaterial('',[e('A',row+'\nЦена | 500 рублей')],prefix.length+row.length-1);
assert(r.included.length===0&&r.omitted.length===1);
console.log('PASS: shared import budget and intact row boundaries');
"""
subprocess.run(['node','-e',code+tests],cwd=ROOT,check=True)
