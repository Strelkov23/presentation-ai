"""Explicit online mode, unconfirmed image, full license credit, original source retained."""
import base64, io
from PIL import Image
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
buf=io.BytesIO()
Image.new('RGB',(480,320),'#336699').save(buf,format='JPEG')
data=base64.b64encode(buf.getvalue()).decode()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.click('#generate')
    page.select_option('#creationImages','commons')
    page.select_option('#creationImageCount','1')
    page.evaluate(r"""img=>{
      const api=PresentationOpenSources;
      window.searches=0;
      api.searchSlideImages=async s=>{searches++;return [{title:'Factory.jpg',author:'Example author',license:'CC BY 4.0',
        licenseUrl:'https://creativecommons.org/licenses/by/4.0/',fileUrl:'https://commons.wikimedia.org/wiki/File:Factory.jpg'}]};
      api.downloadIllustration=async()=>new Blob([Uint8Array.from(atob(img),c=>c.charCodeAt(0))],{type:'image/jpeg'});
      window.sample=validate({theme:themes[0],slides:[{...blank(),heading:'Промышленное оборудование',body:'Завод и станки.',source:'Исходная статья',notes:'Доклад'}]});
      window.before=JSON.stringify(project);window.pending=reviewCreationImages(sample);
    }""",data)
    page.wait_for_function("!document.getElementById('creationImageSkip').disabled")
    row=page.locator('#creationImageList [data-slide-index]')
    assert row.count()==1
    assert not row.locator('input').is_checked()
    assert 'CC BY 4.0' in row.inner_text()
    assert page.evaluate('JSON.stringify(project)===before&&searches===1')
    row.locator('input').check()
    page.click('#creationImageAccept')
    assert page.evaluate(r"""async()=>{const r=await pending,s=r.deck.slides[0];return s.source==='Исходная статья'&&s.notes.startsWith('Доклад')&&s.notes.includes('https://creativecommons.org/licenses/by/4.0/')&&s.notes.includes('https://commons.wikimedia.org/wiki/File:Factory.jpg')&&s.imageAlt.includes('Example author')}""")
    browser.close()
    print('PASS: Commons explicit choice, original text source and full image credit')
