from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    r=p.evaluate("""()=>{const t=validTheme({...themes[0],art:'editorial'}),s={...blank(),heading:'Ключевая идея',body:'Короткий тезис'};const usage=new Map([['editorial:single:3',2]]);const modes=['calm','balanced','varied'];const raw={theme:t,slides:[s,{...s,heading:'Второй тезис'}, {...s,heading:'Третий тезис'}]};return {orders:modes.map(m=>editorialVariantOrder(s,'editorial',usage,'editorial:single:3','side',m)),decks:modes.map(rhythm=>finishNewDeck(raw,3,true,{rhythm}))}}""")
    assert r['orders'][0][0]==3 and r['orders'][2][0]!=3,r['orders']
    assert all(len(x['deck']['slides'])==3 and all(s['body']=='Короткий тезис' for s in x['deck']['slides']) for x in r['decks'])
    assert 'единообразный' in r['decks'][0]['report'] and 'разнообразный' in r['decks'][2]['report']
    assert p.locator('#genRhythm').input_value()=='balanced'
    b.close()
    print('PASS: configurable composition rhythm and content preservation')
