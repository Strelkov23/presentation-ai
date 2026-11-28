from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page()
    p.set_content(html)
    rows=['Выпуск — 120 единиц.','Потребление — 90 единиц.','Инвестиции — 38 млн руб.']
    r=p.evaluate('v=>extractiveDeck("Доклад",v,5,{distribute:true})','\n'.join(rows))
    assert r['actual']==4 and r['shortfall']==1 and r['used']==3,r
    assert [s['body'] for s in r['deck'][1:]]==rows,r
    assert [s['heading'] for s in r['deck'][1:]]==['Выпуск','Потребление','Инвестиции'],r
    r=p.evaluate('v=>extractiveDeck("Доклад",v,5,{distribute:true})','Условия исследования не позволяют оценить статистическую значимость результата.')
    assert r['deck'][1]['heading']==r['deck'][1]['body'].rstrip('.'),r
    r=p.evaluate('()=>extractiveDeck("Доклад","",10,{distribute:true})')
    assert r['outlineOnly'] and r['actual']==5 and r['shortfall']==5,r
    b.close()
    print('PASS: distribute all available evidence, accurate shortfall, intact headings')
