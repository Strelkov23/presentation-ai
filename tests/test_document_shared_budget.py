"""Shared source budget preserves short documents, append mode and intact rows."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'documents.js').read_text(encoding='utf-8')
code=src[src.index('function allocateDocumentMaterial('):src.index('window.allocateDocumentMaterial=')]
const_browser=(ROOT/'browserdocs.js').read_text(encoding='utf-8')
excerpt_code=const_browser[const_browser.index('function distributedDocumentExcerpt('):const_browser.index('window.distributedDocumentExcerpt=')]
tests=r"""
const assert=require('node:assert/strict');
const window={distributedDocumentExcerpt};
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
const paragraph='Методика исследования рассматривает условия и ограничения применения. ';
const text='ВВЕДЕНИЕ. '+paragraph.repeat(150)+' СЕРЕДИНА. '+paragraph.repeat(150)+' ЗАКЛЮЧЕНИЕ. Вывод: требуется независимая проверка.';
const sample=distributedDocumentExcerpt(text,2000);
assert(sample.length<=2000);assert(sample.startsWith('ВВЕДЕНИЕ.'));
assert(sample.includes('ЗАКЛЮЧЕНИЕ. Вывод: требуется независимая проверка.'));
assert.equal(sample.split('[Пропуск: часть документа]').length,3);
assert(sample.split('\n[Пропуск: часть документа]\n').every(v=>text.includes(v)));
assert.equal(distributedDocumentExcerpt('A | B\n'.repeat(500),2000),null);
assert.equal(distributedDocumentExcerpt(text,100),null);
assert.equal(distributedDocumentExcerpt('Короткий текст',2000),'Короткий текст');
r=allocateDocumentMaterial('',[e('research.txt',text),e('second.md',text)],4000);
assert.equal(r.included.length,2);assert(r.value.length<=4000);
assert.equal(r.value.split('ЗАКЛЮЧЕНИЕ. Вывод: требуется независимая проверка.').length,3);
assert(r.included.every(v=>v.shortened));
console.log('PASS: shared import budget and intact row boundaries');
"""
subprocess.run(['node','-e',excerpt_code+code+tests],cwd=ROOT,check=True)
