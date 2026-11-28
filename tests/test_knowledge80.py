from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def inline(m):
    js=(ROOT/m[1]).read_text()
    if m[1]=='knowledge.js':
        js=js.replace("location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname)",'true')
    return '<script>'+js.replace('</script','<\\/script')+'</script>'
html=re.sub(r'<script src="([^"]+)"></script>',inline,(ROOT/'index.html').read_text())
html=html.replace('<script>',"""<script>window.fetch=async()=>({ok:true,json:async()=>({results:[{doc_id:'a.txt',name:'a.txt',location:'',position:1,body:'Первый факт.',matched_terms:1,total_terms:1},{doc_id:'b.txt',name:'b.txt',location:'',position:1,body:'Второй факт.',matched_terms:1,total_terms:1}]})});</script><script>""",1)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    p.click('#generate')
    p.locator('#knowledgePanel summary').click()
    p.fill('#kbQuery','факт')
    p.click('#kbSearch')
    p.wait_for_function("document.querySelectorAll('#kbResults input').length===2 && !document.getElementById('kbSearch').disabled")
    p.click('#kbClearSelection')
    assert p.locator('#kbApply').is_disabled()
    p.select_option('#kbDocumentFilter','a.txt')
    p.click('#kbSelectVisible')
    p.select_option('#kbDocumentFilter','b.txt')
    assert not p.locator('#kbResults input').is_checked()
    p.click('#kbSelectVisible')
    assert 'Отмечено: 2' in p.locator('#kbSelectionSummary').inner_text()
    p.click('#kbApply')
    m=p.input_value('#material')
    assert '[Источник: a.txt]' in m and '[Источник: b.txt]' in m
    assert p.locator('#kbApply').is_disabled()
    p.fill('#material','x'*19999)
    assert p.locator('#kbApply').is_disabled()
    assert 'не помещаются: 2' in p.locator('#kbSelectionSummary').inner_text()
    b.close()
    print('PASS: document filters, persistent selection, duplicate and limit preflight')
