"""Unconfirmed photo choices should not starve other slides."""
import base64, io
from PIL import Image
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

def bitmap(color):
    data=io.BytesIO()
    Image.new('RGB',(480,320),color).save(data,format='JPEG')
    return 'data:image/jpeg;base64,'+base64.b64encode(data.getvalue()).decode()

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.click('#generate')
    page.select_option('#creationImages','library')
    page.select_option('#creationImageCount','2')
    page.select_option('#creationImageDistribution','sequential')
    page.evaluate("""imgs=>{
      window.sample=validate({theme:themes[0],slides:[
        {...blank(),heading:'Промышленное оборудование',body:'Завод выпускает продукцию'},
        {...blank(),heading:'Промышленное оборудование',body:'Завод производит изделия'}]});
      window.creationLibraryAssets=async()=>[
        {id:'a',name:'Завод А',tags:'промышленность оборудование завод',credit:'Архив А',data:imgs[0]},
        {id:'b',name:'Завод Б',tags:'промышленность оборудование завод',credit:'Архив Б',data:imgs[1]}];
      window.before=JSON.stringify(project);
      window.pending=reviewCreationImages(sample);
    }""",[bitmap('red'),bitmap('blue')])
    page.wait_for_function("!document.getElementById('creationImageSkip').disabled")
    rows=page.locator('#creationImageList [data-slide-index]')
    assert rows.count()==2
    for i in range(2):
        assert rows.nth(i).locator('.creationImageChoice option').count()==2
        assert not rows.nth(i).locator('input').is_checked()
        rows.nth(i).locator('input').check()
    assert page.locator('#creationImageAccept').is_disabled()
    assert 'Одна фотография' in page.locator('#creationImageStatus').inner_text()
    rows.nth(1).locator('.creationImageChoice').select_option('1')
    assert page.locator('#creationImageAccept').is_enabled()
    assert 'Одна фотография' not in page.locator('#creationImageStatus').inner_text()
    assert page.evaluate('JSON.stringify(project)===before')
    page.click('#creationImageAccept')
    assert page.evaluate("async()=>{const r=await pending;return r.deck.slides[0].imageAlt.includes('Архив А')&&r.deck.slides[1].imageAlt.includes('Архив Б')}")
    browser.close()
    print('PASS: shared ambiguous choices, duplicate prevention, attribution and unchanged original')
