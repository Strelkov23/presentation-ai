from pathlib import Path
import re,base64,io
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
def bitmap(color):
    buf=io.BytesIO();Image.new('RGB',(480,320),color).save(buf,format='JPEG')
    return 'data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html);p.click('#generate');p.select_option('#creationImages','library')
    p.evaluate("""imgs=>{window.sample=validate({theme:themes[0],slides:[{...blank(),heading:'Промышленное оборудование',body:'Завод выпускает продукцию'}]});window.creationLibraryAssets=async()=>[{id:'a',name:'Завод А',tags:'промышленность оборудование завод',credit:'Архив А',data:imgs[0]},{id:'b',name:'Завод Б',tags:'промышленность оборудование завод',credit:'Архив Б',data:imgs[1]}];window.pending=reviewCreationImages(sample)}""",[bitmap('red'),bitmap('blue')])
    p.wait_for_function("!document.getElementById('creationImageAccept').disabled")
    sel=p.locator('.creationImageChoice')
    assert sel.locator('option').count()==2
    assert not p.locator('#creationImageList input').is_checked()
    sel.select_option('1')
    assert p.locator('#creationImageList input').is_checked()
    assert 'Архив Б' in p.locator('#creationImageList').inner_text()
    p.click('#creationImageAccept')
    assert p.evaluate("async()=> (await pending).deck.slides[0].imageAlt.includes('Архив Б')")
    b.close()
    print('PASS: ambiguous library candidates, explicit selection and attribution')
