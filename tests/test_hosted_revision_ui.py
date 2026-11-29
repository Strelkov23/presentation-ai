"""Browser: explicit consent, minimal payload, preview and manual apply."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.evaluate("""()=>{
      window.sent=[];
      window.PresentationHostedAI={enabled:true,revise:async (body,signal)=>{
        sent.push(body);return {text:'Выпуск увеличился на +5%.',limitations:'Проверены числа'};
      }};
      project=validate({theme:themes[0],slides:[{...blank(),heading:'Тема',body:'Рост +5%.',notes:'Личные заметки',source:'Источник'}]});
      selected=0;changed();window.original=JSON.stringify(project);
      document.getElementById('reviseTextOpen').click();
    }""")
    page.fill('#reviseInstruction','Уточни формулировку')
    assert page.locator('#reviseRun').is_enabled()
    page.once('dialog',lambda dialog:dialog.dismiss())
    page.click('#reviseRun')
    assert page.evaluate('sent.length===0')
    page.once('dialog',lambda dialog:dialog.accept())
    page.click('#reviseRun')
    assert page.input_value('#reviseNew')=='Выпуск увеличился на +5%.'
    assert page.evaluate("sent.length===1&&Object.keys(sent[0]).sort().join(',')==='instruction,limit,original'&&JSON.stringify(project)===original")
    assert page.locator('#revisePreviews .slide').count()==2
    page.on('dialog',lambda dialog:dialog.accept())
    page.click('#reviseApply')
    assert page.evaluate("slide().body==='Выпуск увеличился на +5%.'&&slide().notes==='Личные заметки'&&slide().source==='Источник'")
    page.click('#undo')
    assert page.evaluate('JSON.stringify(project)===original')
    browser.close()
    print('PASS: hosted revision consent, allowlisted payload, preview, source preservation and undo')
