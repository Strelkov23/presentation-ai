"""Generation cancellation and stale draft commit protection."""
from pathlib import Path
import subprocess
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'app.js').read_text(encoding='utf-8')
code=src[src.index('function createGenerationCommitGuard('):src.index('function commitPrepared(')]
test=r"""
const assert=require('node:assert/strict');
let state={project:{slides:[{body:'a'}]},epoch:1,settings:['topic']},open=true;
const make=()=>createGenerationCommitGuard(()=>JSON.stringify(state),()=>open);
let g=make();assert(g());state.project.slides[0].body='b';assert(!g());
state.project.slides[0].body='a';assert(g());state.settings[0]='changed';assert(!g());
g=make();assert(g());open=false;assert(!g());open=true;state.epoch++;assert(!g());
g=make();assert(g());state.project.slides.push({body:'c'});assert(!g());
g=make();state.settings.push(true);assert(!g());
"""
subprocess.run(['node','-e',code+test],cwd=ROOT,check=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    result=p.evaluate(r"""async()=>{
      $('generate').click();
      const session=window.presentationGenerationSession();
      document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true}));
      const cancelled=$('gen').hidden&&window.presentationGenerationSession()!==session;
      $('generate').click();
      $('creationImages').value='none';$('genProof').checked=true;
      const before=JSON.stringify(project),deck=validate({theme:themes[0],slides:[{...blank(),heading:'Новый черновик'}]});
      const result=commitPrepared({deck,report:'Проверка',imageCandidates:[]},'Тест');
      $('topic').value='Изменённая тема';
      $('generatedProofApply').click();
      const rejected=!(await result)&&JSON.stringify(project)===before;
      const acceptedResult=commitPrepared({deck,report:'Проверка',imageCandidates:[]},'Тест');
      $('generatedProofApply').click();
      const accepted=await acceptedResult;
      return {cancelled,rejected,accepted,heading:project.slides[0].heading};
    }""")
    assert result=={'cancelled':True,'rejected':True,'accepted':True,'heading':'Новый черновик'},result
    browser.close()
    print('PASS: Escape cancellation and stale draft rejection')
