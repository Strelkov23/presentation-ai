"""Deck-wide reservation preserves stronger matches and requires review of fallback."""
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
    result=page.evaluate(r"""imgs=>{
      const a={id:'a',name:'Фотография А',tags:'оборудование завод станки производство промышленность',credit:'Архив А',data:imgs[0]};
      const b={id:'b',name:'Фотография Б',tags:'оборудование завод',credit:'Архив Б',data:imgs[1]};
      const slides=[{...blank(),heading:'Оборудование',body:'Завод и станки.'},
        {...blank(),heading:'Промышленность и производство',body:'Оборудование завода, станки.'}];
      const assets=[a,b],entries=slides.map((s,i)=>({s,i}));
      const plan=creationLibraryReservations(entries,assets,creationLibraryRank);
      window.sample=validate({theme:themes[0],slides});
      window.creationLibraryAssets=async()=>assets;
      window.before=JSON.stringify(project);
      window.pending=reviewCreationImages(sample);
      return {owners:[...plan.owners],first:creationLibraryRank(slides[0],assets).choice?.a.id,
          second:creationLibraryRank(slides[1],assets).choice?.a.id};
    }""",[bitmap('red'),bitmap('blue')])
    assert result['first']=='a' and result['second']=='a' and ['a',1] in result['owners'],result
    page.wait_for_function("!document.getElementById('creationImageSkip').disabled")
    rows=page.locator('#creationImageList [data-slide-index]')
    assert rows.count()==2
    assert not rows.nth(0).locator('input').is_checked()
    assert rows.nth(1).locator('input').is_checked()
    assert 'Архив Б' in rows.nth(0).inner_text()
    assert 'Архив А' in rows.nth(1).inner_text()
    rows.nth(0).locator('input').check()
    assert page.evaluate('JSON.stringify(project)===before')
    page.click('#creationImageAccept')
    assert page.evaluate("""async()=>{const r=await pending;return r.deck.slides[0].imageAlt.includes('Архив Б')&&r.deck.slides[1].imageAlt.includes('Архив А')}""")
    browser.close()
    print('PASS: stronger deck-wide photo match, explicit alternative review, no source mutation')
