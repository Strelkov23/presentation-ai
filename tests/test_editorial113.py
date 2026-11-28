from pathlib import Path
import re,json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    result=p.evaluate("""()=>{const t=validTheme({...themes[0],art:'editorial'}),s={...blank(),heading:'Ключевая идея',body:'Короткий тезис',notes:'Доклад',source:'Источник'};return [[s,5],[s,6],[{...s,body:'Первый тезис\\nВторой тезис'},8],[{...s,body:'Первый тезис\\nВторой тезис'},9]].map(([s,v])=>{const out=editorialCandidate(s,t,v);return {out,quality:out?presentationQualityReport({theme:t,slides:[out]}):null}})}""")
    assert all(r['out'] and r['out']['notes']=='Доклад' and not r['quality']['flagged'] for r in result),result
    assert len({json.dumps([(o['kind'],o['x'],o['y'],o['w'],o['h']) for o in r['out']['elements']]) for r in result})==4
    b.close()
    print('PASS: four new automatic editorial compositions and content retention')
