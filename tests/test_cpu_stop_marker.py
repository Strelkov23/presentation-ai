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
console.log('PASS: stop only after complete compact answers, no acceptance of incomplete content');
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
