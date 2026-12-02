from pathlib import Path
import re,base64,io
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
def bitmap(w,h):
    buf=io.BytesIO();Image.new('RGB',(w,h),'#3a8b99').save(buf,format='JPEG')
    return 'data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    r=p.evaluate("""imgs=>{const s={...blank(),heading:'Природа',body:'Лес и растения',layout:'image'};return imgs.map((image,i)=>{const v={...s,image},o=creationImageAlternatives(v,themes[0],i);return o[recommendCreationImageLayout(v,o,i)].label})}""",[bitmap(480,320),bitmap(320,480),bitmap(320,480)])
    # A horizontal image may use either safe layout when the measured
    # photo area and text sizes favor a side-by-side composition.
    assert r[0] in ('По пропорциям · фото над текстом','По пропорциям · фото слева'),r
    assert r[1:]==['По пропорциям · фото справа','По пропорциям · фото слева'],r
    p.click('#generate');p.select_option('#creationImages','library');p.select_option('#creationImageComposition','adaptive')
    p.evaluate("""img=>{window.sample=validate({theme:themes[0],slides:[{...blank(),heading:'Природа',body:'Лес и растения'}]});window.creationLibraryAssets=async()=>[{id:'1',name:'Природа',tags:'лес природа',data:img}];window.pending=reviewCreationImages(sample)}""",bitmap(480,320))
    p.wait_for_function("!document.getElementById('creationImageAccept').disabled")
    assert 'рекомендуется' in p.locator('.creationImageLayout option:checked').inner_text()
    p.click('#creationImageAccept')
    assert p.evaluate("async()=> (await pending).deck.slides[0].layout==='free'")
    b.close()
    print('PASS: aspect-aware recommended layout, adaptive opt-in and final editable composition')
