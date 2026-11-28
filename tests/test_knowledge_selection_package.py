from pathlib import Path
import re
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.route('http://127.0.0.1:8765/',lambda route:route.fulfill(content_type='text/html',body=html))
    rows=[{'doc_id':'a'*64,'name':'Отчёт.txt','body':'Первый текст','position':1,'location':'','matched_terms':1,'total_terms':1},{'doc_id':'b'*64,'name':'Отчёт.txt','body':'Второй текст','position':1,'location':'','matched_terms':1,'total_terms':1}]
    page.route('**/api/knowledge/search',lambda route:route.fulfill(json={'results':rows}))
    page.goto('http://127.0.0.1:8765/')
    page.evaluate("""() => {
      document.getElementById('kbQuery').value='отчёт';
      document.getElementById('kbSearch').click();
    }""")
    page.wait_for_function("document.getElementById('kbDocumentFilter').options.length===3")
    result=page.evaluate("""() => {
      const filter=document.getElementById('kbDocumentFilter');
      filter.value='a'.repeat(64);filter.dispatchEvent(new Event('change'));
      const plan=knowledgeInsertionPlan('',[{name:'Отчёт.txt',location:'',body:'Первый текст'}],new Set([0]));
      const repeat=knowledgeInsertionPlan(plan.material,[{name:'Отчёт.txt',location:'',body:'Первый текст'}],new Set([0]));
      return {labels:[...filter.options].map(o=>o.text),visible:document.querySelectorAll('#kbResults input').length,repeat:repeat.duplicate,unchanged:plan.material===repeat.material};
    }""")
    assert result['labels'][1]!=result['labels'][2] and result['visible']==1, result
    assert result['repeat']==1 and result['unchanged'],result
    browser.close()
    print('PASS: document ID filters and source insertion duplicate handling')
