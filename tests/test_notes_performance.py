"""Notes and unfiltered search avoid unnecessary rendering on large projects."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    p.evaluate("""()=>{
      project=validate({theme:themes[0],slides:Array.from({length:100},(_,i)=>({...blank(),heading:'Слайд '+(i+1),body:'Тезис '+(i+1),notes:'Заметка '+i}))});
      selected=49;changed();
      window.originalCanvas=document.getElementById('stage').firstElementChild;
      window.originalThumbs=[...document.querySelectorAll('#thumbs .mini .slide')];
    }""")
    p.locator('#notes').evaluate("""e=>{e.value='Уникальный новый комментарий';e.dispatchEvent(new Event('input',{bubbles:true}))}""")
    assert p.evaluate("slide().notes")=='Уникальный новый комментарий'
    assert p.evaluate("document.getElementById('stage').firstElementChild===originalCanvas")
    assert p.evaluate("[...document.querySelectorAll('#thumbs .mini .slide')].every((n,i)=>n===originalThumbs[i])")
    p.fill('#slideSearch','уникальный новый')
    assert p.locator('#thumbs .thumb:visible').count()==1
    p.locator('#notes').evaluate("""e=>{e.value='Иное содержание';e.dispatchEvent(new Event('input',{bubbles:true}))}""")
    assert p.locator('#slideSearchEmpty').is_visible()
    assert p.evaluate("document.getElementById('stage').firstElementChild===originalCanvas")
    p.fill('#slideSearch','')
    assert p.locator('#thumbs .thumb:visible').count()==100
    p.evaluate("document.getElementById('undo').click()")
    assert p.evaluate("slide().notes")=='Уникальный новый комментарий'
    p.evaluate("document.getElementById('redo').click()")
    assert p.evaluate("slide().notes")=='Иное содержание'
    browser.close()
    print('PASS: 100-slide notes preserve canvas and previews, active search and history')
