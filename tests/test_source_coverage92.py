from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page()
    p.set_content(html)
    material='[Источник: Первый.pdf]\n## Результаты\nВыпуск составил 120 единиц.\n## Выводы\nПоказано увеличение выпуска.\n## Методы\nУстановлено влияние показателя.\n[Источник: Второй.pdf]\nНаблюдения проводились отдельно.'
    r=p.evaluate('v=>extractiveDeck("Доклад",v,3,{distribute:true})',material)
    assert r['actual']==3 and r['used']==2,r
    assert r['documentCoverage']==[{'document':'Первый.pdf','total':3,'used':1},{'document':'Второй.pdf','total':1,'used':1}],r
    assert len(r['omitted'])==2 and all('Первый.pdf' in x['source'] for x in r['omitted']),r
    assert 'Второй.pdf' in r['deck'][2]['source']
    full=p.evaluate('v=>extractiveDeck("Доклад",v,5,{distribute:true})',material)
    assert not full['omitted'] and full['used']==4,full
    b.close()
    print('PASS: document-balanced extraction, original order, exact omissions and coverage')
