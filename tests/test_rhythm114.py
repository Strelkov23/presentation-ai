from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    r=p.evaluate("""()=>{const t=validTheme({...themes[0],art:'editorial'}),s={...blank(),heading:'Ключевая идея',body:'Короткий тезис'};const a=editorialCandidate(s,t,3),b=editorialCandidate(s,t,4);return {first:editorialVariantOrder(s,'editorial')[0],alternate:editorialVariantOrder(s,'editorial',new Map(),'editorial:single:3','side')[0],rhythm:presentationQualityReport({theme:t,slides:[a,a,b]}).rhythm}}""")
    assert r['first']==3 and r['alternate']==4,r
    assert r['rhythm']['unique_geometries']==2 and r['rhythm']['adjacent_repeats']==[[1,2]] and r['rhythm']['palettes']==1,r
    b.close()
    print('PASS: visual family alternation and descriptive deck rhythm statistics')
