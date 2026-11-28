from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.evaluate("""() => {
      project=validate({theme:themes[0],slides:[{...blank(),heading:'Тема',body:'Первый текст',source:'Источник',notes:'Заметки'}]});
      selected=0;changed();window.originalRevision=JSON.stringify(project);
      document.getElementById('reviseTextOpen').click();
    }""")
    page.fill('#reviseNew','Уточнённый текст')
    page.click('#revisePreview')
    assert page.locator('#revisePreviews .slide').count()==2
    assert page.evaluate('JSON.stringify(project)===originalRevision')
    page.click('#reviseApply')
    assert page.evaluate("slide().body==='Уточнённый текст' && slide().source==='Источник' && slide().notes==='Заметки'")
    page.evaluate("document.getElementById('undo').click()")
    assert page.evaluate('JSON.stringify(project)===originalRevision')
    browser.close()
    print('PASS: targeted revision preview, apply and undo')
