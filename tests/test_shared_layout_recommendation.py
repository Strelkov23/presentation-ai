"""Production layout classification, including grouped numeric data."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
def extract(path,start,end):
    source=(root/path).read_text(encoding='utf-8')
    begin=source.index(start)
    return source[begin:source.index(end,begin)]
code=(
    extract('app.js','const slide=()=>','function renderBarChart')+
    extract('app.js','function recommendedStructuredLayout','function renderSlide')+
    extract('design.js','function safeLayout(','// Cache only within')+
    extract('free.js','function recommend(s)',"$('autoLayout').onclick")
)
checks=r"""
const assert=require('node:assert/strict');
const base={layout:'body',source:'Материал',body:'',image:''};
const cases=[
 ['А | 1 234,5\nБ | −2,5','chart'],
 ['А | +5\nБ | 0','chart'],
 ['А | 1\u202f234.5\nБ | 2','chart'],
 ['А | 1.0000000000000001\nБ | 2','process'],
 ['А | 1 | 2\nБ | 3','body'],
 ['А\n---\nБ','body'],
 ['А\nОписание\n---\nБ\nОписание','comparison'],
 ['А | 1\nА | 2','process'],
 ['А | 1\nа | 2','process'],
 ['Действие | Описание\nДействие 2 | Описание','process']
];
for(const [body,want] of cases){
 assert.equal(safeLayout({...base,body}),want,body);
 assert.equal(recommend({...base,body}),want,body);
}
const unsourced={...base,source:'',body:'А | 1\nБ | 2'};
assert.equal(safeLayout(unsourced),'process');
assert.equal(recommend(unsourced),'chart');
for(const layout of ['title','quote','free']){
 const slide={...base,layout,body:'А | 1\nБ | 2'};
 assert.equal(safeLayout(slide),layout);
 assert.equal(recommend(slide),layout);
}
assert.equal(safeLayout({...base,image:'data',body:'Подпись'}),'image');
assert.equal(safeLayout({...base,layout:'chart',body:'А | 0xFF'}),'body');
assert.equal(safeLayout({...base,layout:'comparison',body:'А\n---\nБ'}),'body');
console.log('PASS: shared manual and automatic layout classifier');
"""
subprocess.run(['node','-e',code+checks],check=True)
