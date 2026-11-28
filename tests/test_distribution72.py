from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page()
    p.set_content(html)
    rows=['Выпуск составил 120 единиц.','Спрос составил 90 единиц.','Объём запасов равен 30 единицам.','Период наблюдения — один год.']
    material='[Источник: Отчёт.pdf]\n[Страница 1]\n'+'\n'.join(rows[:3])+'\n[Страница 2]\n'+rows[3]
    r=p.evaluate('m=>extractiveDeck("Доклад",m,5,{distribute:true})',material)
    assert r['actual']==5 and r['shortfall']==0,r
    assert [s['body'] for s in r['deck'][1:]]==rows,r
    assert all('Страница 1' in s['source'] for s in r['deck'][1:4])
    assert 'Страница 2' in r['deck'][4]['source']
    assert all(s['body'] in s['notes'] for s in r['deck'][1:])
    short=p.evaluate('m=>extractiveDeck("Доклад",m,10,{distribute:true})',material)
    assert short['actual']<10 and short['shortfall']==10-short['actual']
    assert '\n'.join(s['body'] for s in short['deck'][1:]).splitlines()==rows
    b.close()
    print('PASS: distribute complete excerpts, preserve attribution, no invented filler')
