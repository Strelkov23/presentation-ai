from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
html=html.replace("const local=location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname);","const local=true;",1)
html=html.replace('<script>', '''<script>window.fetch=async (url,options)=>({ok:true,json:async()=>url==='/api/models'?{models:['demo:local']}:{slides:[{layout:'title',heading:'Доклад'},{layout:'body',heading:'Группа',body:'32 человека'}],report:{stages:['Черновик'],matched_quotes:0,warnings:[],limitations:'Проверка',missing_numeric_evidence:[{fragment:'M01',document:'Статья',location:'стр. 7',text:'Выборка 64 человека.',values:['64']}]}}});</script><script>''',1)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.on('dialog',lambda d:d.accept())
    p.set_content(html)
    p.click('#generate');p.select_option('#genmode','ai');p.fill('#topic','Доклад');p.click('#makeai')
    p.wait_for_function("!document.getElementById('lastAiReportOpen').disabled")
    original=p.evaluate('JSON.stringify(project)')
    p.click('#lastAiReportOpen');p.check('[data-evidence-row="0"]');p.click('#lastAiEvidencePreview')
    p.click('#generatedProofCancel');assert p.evaluate('JSON.stringify(project)')==original
    p.click('#lastAiReportOpen');p.check('[data-evidence-row="0"]');p.click('#lastAiEvidencePreview');p.click('#generatedProofApply')
    assert p.evaluate("project.slides.length===3&&project.slides[2].body==='Выборка 64 человека.'")
    p.click('#undo');assert p.evaluate('JSON.stringify(project)')==original
    b.close()
    print('PASS: source excerpt preview, cancellation, insertion, and undo')
