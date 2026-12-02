"""Assistant context selection and cloud-safe conversation history."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'assistantchat.js').read_text(encoding='utf-8')
code=src[src.index(' const visibleObjects='):src.index(' window.assistantChatPresentationContext=')].replace(' window.assistantChatVisibleContext=context;','')
code+=src[src.index(' function safeSources('):src.index(' window.assistantDocumentAnswerPayload=')]
code+=src[src.index(' function revisionHandoff('):src.index(' window.assistantChatRevisionHandoff=')]
code+=src[src.index(' function conversationHistory('):src.index(' window.assistantChatHistoryProjection=')]
tests=r"""
const assert=require('node:assert/strict');
const deck={slides:[{layout:'free',heading:'Устаревший',elements:[{kind:'text',text:'Первый'},{kind:'text',text:'Скрытый',hidden:true},{kind:'photo',text:'Фото'},{kind:'text',text:'Невидимый',opacity:0},{kind:'text',text:'Второй'}]},{layout:'body',heading:'Заголовок',body:'Тезис',notes:'Закрытые заметки'}]};
assert.equal(presentationContext(deck,0,'selection',[4,1,0,2,3,4]),'Первый\nВторой');
assert.equal(presentationContext(deck,0,'selection',[]),'');
assert.equal(presentationContext(deck,1,'selection',[0]),'');
assert.equal(presentationContext(deck,0,'slide'),'Первый\nВторой');
assert(!presentationContext(deck,1,'deck').includes('Закрытые заметки'));
assert(!presentationContext(deck,0,'outline').includes('Устаревший'));
assert.equal(presentationContext({slides:[{layout:'free',elements:[{kind:'text',text:'x'.repeat(4001)}]}]},0,'selection',[0]),null);
const rows=Array.from({length:6},(_,i)=>({question:'Вопрос '+i,answer:'Ответ '+i}));
rows.push({question:'Поиск: тест',answer:'Не найдено'},{question:'Документы',answer:'Выдержки',kind:'documents'},{question:'Поиск',answer:'Результат',webSources:[{}]},{question:'По документам',answer:'Результат',sources:[{}]});
const remote=conversationHistory(rows,true);
assert.equal(remote.length,4);
assert.equal(remote[0].question,'Вопрос 2');
assert.equal(remote.at(-1).question,'Вопрос 5');
assert(remote.every(r=>Object.keys(r).length===2));
assert.equal(conversationHistory(rows,false).length,4);
assert.equal(conversationHistory(rows,false)[0].question,'Поиск: тест');
assert.equal(conversationHistory([],true).length,0);
const targetFor=(s,key,index)=>s.layout==='free'?(s.elements[index]?.kind==='text'&&!s.elements[index]?.hidden&&s.elements[index]?.opacity!==0?{}:null):key==='body'?{}:null;
assert.deepEqual(revisionHandoff(deck.slides[1],[],'  Сократи текст  ',targetFor),{field:'body',instruction:'Сократи текст'});
assert.deepEqual(revisionHandoff(deck.slides[0],[4],'Уточни',targetFor),{field:'object:4',instruction:'Уточни'});
for(const ids of [[],[0,4],[1],[2],[3],[99]])assert.equal(revisionHandoff(deck.slides[0],ids,'Уточни',targetFor),null);
assert.equal(revisionHandoff(deck.slides[1],[],'x'.repeat(1001),targetFor),null);
assert.equal(revisionHandoff(deck.slides[1],[],' ',targetFor),null);
assert.equal(revisionHandoff(deck.slides[1],[],'Правка',null),null);
const sources=[{id:'K1',name:'Отчёт.txt',location:'[Страница 2]',position:1,quote:'Выпуск составил 120 тонн.'}];
const payload=documentAnswerPayload('Каков выпуск?',sources);
assert(payload.question.endsWith('Каков выпуск?'));assert(payload.context.includes(sources[0].quote));assert.deepEqual(payload.history,[]);
assert.equal(documentAnswerPayload('x'.repeat(1200),sources),null);
assert.equal(documentAnswerPayload('Вопрос',[]),null);
assert.equal(documentAnswerPayload('Вопрос',[{...sources[0],id:'K9'}]),null);
assert(hasKnownDocumentReferences('Выпуск 120 тонн [K1].',sources));
assert(!hasKnownDocumentReferences('Выпуск 120 тонн [K2].',sources));
assert(!hasKnownDocumentReferences('Выпуск 120 тонн [K1] [K9].',sources));
assert(!hasKnownDocumentReferences('Выпуск 120 тонн.',sources));
assert(!hasKnownDocumentReferences('',sources));
assert.equal(conversationHistory([{question:'Документы',answer:'Ответ [K1]',kind:'documents',sources}],true).length,0);
console.log('PASS: selected visible context, filtered history, guarded revision and document payload');
"""
subprocess.run(['node','-e',code+tests],cwd=ROOT,check=True)
