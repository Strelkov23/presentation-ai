"""Ensure internal routing marker and slide-editor instructions never reach compact models."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./browserai.js');
const assert=require('node:assert/strict');
const ai=PresentationBrowserAI;
let params;
const engine={chat:{completions:{create:async p=>{params=p;return {choices:[{message:{content:'Ответ'}}]}}}}};
(async()=>{
 await ai.requestText(engine,'Ответь на вопрос для слайда.\nЧто такое Госплан?\nОбъясни кратко.',220);
 assert.equal(params.messages[0].content,'Отвечай на вопросы по-русски кратко и по существу.');
 assert.equal(params.messages[1].content,'Что такое Госплан?\nОбъясни кратко.');
 assert.ok(!params.messages.some(m=>m.content.includes('редактор презентаций')));
 await ai.requestText(engine,'Верни JSON со слайдами.',220);
 assert.ok(params.messages[0].content.includes('редактор презентаций'));
 assert.equal(params.messages[1].content,'Верни JSON со слайдами.');
 console.log('PASS: compact question system prompt isolated from structured generation');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
