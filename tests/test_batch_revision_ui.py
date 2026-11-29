from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[
        {...blank(),heading:'Рост',body:'Рост +5%.',source:'Источник А',notes:'Доклад'},
        {...blank(),heading:'Выпуск',body:'Выпуск 7 тонн.',source:'Источник Б'},
        {...blank(),layout:'chart',heading:'Данные',body:'2024 | 20'},
        {...blank(),layout:'free',heading:'Ручной',body:'Ручной текст',elements:[{kind:'text',text:'Ручной текст'}]}]});
      selected=0;changed();window.original=JSON.stringify(project);
      window.PresentationHostedAI={enabled:true,reviseBatch:async body=>{
        window.sent=body;return {revisions:[{id:2,text:'Объём выпуска 7 тонн.'},{id:1,text:'Увеличение +5%.'}]};
      }};
      document.getElementById('batchRevisionOpen').click();
    }""")
    page.on('dialog',lambda dialog:dialog.accept())
    assert page.locator('#batchRevisionSlides input').count()==2
    page.locator('#batchRevisionSlides input').nth(1).check()
    page.fill('#batchRevisionInstruction','Уточни')
    page.click('#batchRevisionRun')
    assert page.locator('#batchRevisionPreview section').count()==2
    assert page.evaluate("sent.targets.length===2&&JSON.stringify(project)===original")
    page.locator('#batchRevisionPreview input').nth(0).check()
    page.locator('#batchRevisionPreview input').nth(1).uncheck()
    page.click('#batchRevisionApply')
    assert page.evaluate("""()=>slide().body==='Увеличение +5%.'&&slide().source==='Источник А'&&slide().notes==='Доклад'&&project.slides[1].body==='Выпуск 7 тонн.'&&JSON.stringify(project.slides.slice(2))===JSON.stringify(JSON.parse(original).slides.slice(2))""")
    page.click('#undo')
    assert page.evaluate('JSON.stringify(project)===original')
    browser.close()
    print('PASS: batch preview, selective apply, protected slides, single undo')
