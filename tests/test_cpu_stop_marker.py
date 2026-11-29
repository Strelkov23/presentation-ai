"""Verify CPU worker early-stop recognition without running inference."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const context={self:{postMessage(){}},console};
vm.createContext(context);
vm.runInContext(fs.readFileSync('browserai-cpu.js','utf8'),context);
const check=context.compactAnswerComplete;
const prompt='Напиши ОДИН содержательный слайд на русском языке.';
assert.equal(check('ЗАГОЛОВОК: Госплан\nТЕЗИСЫ: Объяснение принципов планирования.\nКОНЕЦ\n',prompt),true);
assert.equal(check('ЗАГОЛОВОК: Госплан\nТЕЗИСЫ: Объяснение принципов планирования.',prompt),false);
assert.equal(check('ЗАГОЛОВОК: Госплан\nКОНЕЦ',prompt),false);
assert.equal(check('ЗАГОЛОВОК: Госплан\nТЕЗИСЫ: Объяснение.\nКОНЕЦ', 'Создай план'),false);
assert.equal(check('{"slides":[{"heading":"Тема","body":"Тезисы"}]}',prompt),true);
assert.equal(check('{"slides":[{"heading":"Тема","body":"Тезисы"}',prompt),false);
assert.equal(check('{"slides":[{"heading":"Тема","body":""}]}',prompt),false);
assert.equal(check('{"slides":[]}',prompt),false);
const direct='Ответь на вопрос для слайда.\nЧто такое Госплан?';
assert.equal(check('Конечно! Вот ответ на ваш вопрос с использованием формата, который вы описали. Слайд 1.',direct),false);
assert.equal(check('Следую формату ответа из задания. Вот общие рекомендации по подготовке материала.',direct),false);
assert.equal(check('Конечно! Госплан занимался согласованием хозяйственных задач и определением приоритетов.',direct),false);
assert.equal(check('Госплан занимался согласованием хозяйственных задач. Он сопоставлял потребности с доступными ресурсами.',direct),true);
console.log('PASS: stop only after complete compact answers, no acceptance of incomplete content');
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
