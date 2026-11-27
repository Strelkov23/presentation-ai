from pathlib import Path
from playwright.sync_api import sync_playwright
p=Path(__file__).resolve().parents[1];s=(p/'index.html').read_text()
for f in ['vendor/pptxgen.bundle.js','app.js','free.js','library.js','ai.js','documents.js','design.js','visuals.js']:
    js=(p/f).read_text()
    if f=='ai.js':js=js.replace("const local=location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname);",'const local=true;')
    s=s.replace(f'<script src="{f}"></script>','<script>'+js.replace('</script','<\\/script')+'</script>')
s=s.replace('<script>', '''<script>window.fetch=async (url,options)=>({ok:true,json:async()=>url==='/api/models'?{models:['demo:local']}:{slides:[{heading:'Тест ИИ',layout:'title'},{heading:'Вывод',layout:'body',body:'Черновик',notes:'Доклад'}]}});</script><script>''',1)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1400,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.on('dialog',lambda d:d.accept());page.set_content(s);page.click('#generate');page.select_option('#genmode','ai');page.fill('#topic','Тема');page.click('#loadmodels');page.wait_for_function("document.getElementById('aimodel').value==='demo:local'");page.click('#makeai');page.wait_for_function("project.slides[0].heading==='Тест ИИ'");assert page.evaluate('project.slides[1].notes')=='Доклад';page.click('#undo');assert page.evaluate('project.slides.length')==4;assert not errors,errors;b.close();print('PASS: AI UI with mock fetch, model selection, generation, undo')
