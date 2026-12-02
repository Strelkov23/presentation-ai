"""Match source photographs to the article section rather than arbitrary slides."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./opensources.js');
const assert=require('node:assert/strict');
const api=PresentationOpenSources;
const names=['Tower.jpg','Building.jpg','Restoration.png','Missing.jpg'];
const wiki=[
 '{{Infobox','| image = Tower.jpg','}}',
 '== Строительство ==','[[Файл:Building.jpg|мини|Строительство башни]]',
 '=== Реставрация ===','<gallery>','File:Restoration.png|Работы по реставрации','</gallery>',
 '[[File:Unrelated.jpg|text]]'
].join('\n');
const sections=api.articleImageSections(wiki,names);
assert.deepEqual(sections.get('tower jpg'),['']);
assert.deepEqual(sections.get('building jpg'),['строительство']);
assert.deepEqual(sections.get('restoration png'),['реставрация']);
assert.equal(sections.has('missing jpg'),false);
const article={title:'Эйфелева башня'};
const slides=[
 {i:1,s:{heading:'О теме',body:'Общие сведения о сооружении'}},
 {i:2,s:{heading:'Строительство',body:'Работы по монтажу металлических конструкций'}},
 {i:3,s:{heading:'Реставрация',body:'Ремонт опор и защитного покрытия'}},
 {i:4,s:{heading:'Туризм',body:'Посещение смотровых площадок'}},
];
const building={title:'Building.jpg',description:'Монтаж металлических конструкций'};
assert.equal(api.imageRelevance(building,slides[1],article,sections).kind,'section');
assert.equal(api.imageRelevance(building,slides[3],article,sections).kind,'general');
assert.equal(api.imageRelevance(building,slides[1],article,new Map()).kind,'metadata');
const fakeForms={title:'Башня.jpg',description:'Башня башням башнях башнями'};
assert.equal(api.imageRelevance(fakeForms,{s:{heading:'Башня',body:'Башнями башням башнях'}},{title:''},new Map()).score,0);
const generic={title:'Результаты исследования.jpg',description:'Анализ данных и информация'};
assert.equal(api.imageRelevance(generic,{s:{heading:'Результаты исследования',body:'Анализ данных и информация'}},{title:''},new Map()).score,0);
assert.equal(api.imageRelevance({title:'Металлические конструкции.jpg',description:'Монтаж конструкций'},slides[1],article,new Map()).kind,'general');
assert.equal(api.imageRelevance({title:'Промышленное оборудование.jpg',description:'Завод'},{s:{heading:'Промышленное оборудование',body:'Завод производит продукцию'}},{title:''},new Map()).kind,'metadata');
assert(!api.commonsSearchTerms('Результаты исследования и анализ данных'));
assert.equal(api.commonsSearchTerms('Анализ промышленного оборудования'),'промышленного оборудования');
const order=api.orderIllustrationSlots(slides,5,new Set(),0,1,s=>api.imageRelevance(building,s,article,sections));
assert.equal(order[0].i,2);
assert.equal(api.imageRelevance({title:'Tower.jpg'},slides[0],article,sections).kind,'section');
assert.equal(api.imageRelevance({title:'Unrelated.jpg',description:'Эйфелева башня'},slides[3],article,sections).score,0);
(async()=>{
 const result=await api.loadImageSections({id:42},names.map(title=>({title})),async(url,options)=>{
  const u=new URL(url);assert.equal(u.origin,'https://ru.wikipedia.org');assert.equal(u.searchParams.get('pageid'),'42');assert.equal(u.searchParams.get('prop'),'wikitext');assert.equal(options.credentials,'omit');
  return {ok:true,json:async()=>({parse:{wikitext:wiki}})};
 });
 assert.deepEqual([...result],[...sections]);
 console.log('PASS: article-section image matching, metadata fallback and contextual slot ranking');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
