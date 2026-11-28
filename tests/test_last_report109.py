from pathlib import Path
import re, json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def inline(m):
    s=(ROOT/m[1]).read_text()
    if m[1]=='ai.js':s=s.replace("const local=location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname);",'const local=true;')
    return '<script>'+s.replace('</script','<\\/script')+'</script>'
html=re.sub(r'<script src="([^"]+)"></script>',inline,(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
    p.on('dialog',lambda d:d.accept())
    p.set_content(html)
    p.evaluate("""()=>{window.fetch=async(path)=>({ok:true,json:async()=>path==='/api/models'?{models:['local:test']}:{slides:[{heading:'Доклад',layout:'title'},{heading:'Группа',body:'32 человека'}],report:{stages:['Черновик'],matched_quotes:0,warnings:[],limitations:'Проверить',numeric_coverage:{source_values:2,visible_values:1,notes_only:[],absent:['64']},coverage:{supported_slides:0,content_slides:1,distinct_quotes:0,used_fragments:0,total_fragments:1},missing_numeric_evidence:[{fragment:'M01',document:'Статья',location:'стр. 2',values:['64'],text:'Выборка 64 человека.'}]}}})}""")
    p.click('#generate')
    p.select_option('#genmode','ai')
    p.fill('#topic','Доклад')
    p.click('#makeai')
    p.wait_for_function("!document.getElementById('lastAiReportOpen').disabled")
    p.click('#lastAiReportOpen')
    assert 'Выборка 64 человека.' in p.locator('#lastAiReportBody').inner_text()
    assert 'Статья' in p.locator('#lastAiReportBody').inner_text()
    with p.expect_download() as info:p.click('#lastAiReportSave')
    d=json.loads(Path(info.value.path()).read_text())
    assert d['report']['missing_numeric_evidence'][0]['values']==['64']
    p.click('#lastAiReportClose')
    p.evaluate("()=>{project.slides[0].heading='Изменено';changed()}")
    p.click('#lastAiReportOpen')
    assert 'изменена' in p.locator('#lastAiReportContext').inner_text()
    b.close()
    print('PASS: post-generation report, exact missing source, JSON export, stale report warning')
