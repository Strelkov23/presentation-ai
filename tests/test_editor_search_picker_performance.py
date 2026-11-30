"""Editor search cache and object picker reuse, browser regression."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(editor_html())
    result=page.evaluate(r"""()=>{
      const s={...blank(),heading:'Объём производства',notes:'Доклад',layout:'free',
        elements:validElements([{kind:'text',text:'Исходный текст',x:10,y:15,w:40,h:15},{kind:'rect',x:55,y:15,w:20,h:15}])};
      project=validate({theme:themes[0],slides:[s,{...blank(),heading:'Другой слайд'}]});selected=0;changed();
      const p=slide(),sel=$('elementSelect'),first=sel.options[0];
      searchableSlideText(p);const entry=slideSearchIndex.get(p);
      searchableSlideText(p);
      const cacheReuse=entry===slideSearchIndex.get(p);
      elementIndex=1;syncFree();
      const selectReuse=sel.options[0]===first&&sel.value==='1';
      p.elements[0].x=12;syncFree();
      const geometryReuse=sel.options[0]===first;
      p.elements[0].text='Новый текст';changed();
      const labelUpdated=sel.options[0]===first&&first.textContent.includes('Новый текст');
      $('slideSearch').value='новый текст';filterSlideList();
      const searchUpdated=!$('thumbs').querySelector('[data-slide-index="0"]').hidden&&$('thumbs').querySelector('[data-slide-index="1"]').hidden;
      p.elements[0].hidden=true;changed();
      const hiddenExcluded=$('thumbs').querySelector('[data-slide-index="0"]').hidden;
      $('slideSearch').value='объем';filterSlideList();
      const normalized=!$('thumbs').querySelector('[data-slide-index="0"]').hidden;
      return {cacheReuse,selectReuse,geometryReuse,labelUpdated,searchUpdated,hiddenExcluded,normalized};
    }""")
    assert all(result.values()),result
    assert not errors,errors
    browser.close()
    print('PASS: cached search, live mutation invalidation, object picker node reuse')
