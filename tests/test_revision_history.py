"""Browser: iterative revision history, restore, field isolation, clear, no autosave."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.evaluate("""()=>{
      window.sent=[];
      window.PresentationHostedAI={enabled:true,revise:async (body)=>{
        sent.push(body);return {text:sent.length===1?'Первый вариант +5%.':'Второй вариант +5%.'};
      }};
      project=validate({theme:themes[0],slides:[{...blank(),heading:'Тема',body:'Рост +5%.',source:'Источник'}]});
      selected=0;changed();window.original=JSON.stringify(project);
      document.getElementById('reviseTextOpen').click();
    }""")
    page.on('dialog',lambda dialog:dialog.accept())
    for instruction in ['Уточни','Сократи ещё']:
        page.fill('#reviseInstruction',instruction)
        page.click('#reviseRun')
    assert page.locator('#revisionHistoryList button').count()==2
    assert page.evaluate("sent[1].original==='Первый вариант +5%.'&&Object.keys(sent[1]).sort().join(',')==='instruction,limit,original'")
    assert page.evaluate('JSON.stringify(project)===original')
    page.locator('#revisionHistoryList button').first.click()
    assert page.input_value('#reviseNew')=='Первый вариант +5%.'
    assert page.locator('#revisePreviews .slide').count()==2
    page.select_option('#reviseField','heading')
    assert page.locator('#revisionHistory').is_hidden()
    page.select_option('#reviseField','body')
    assert page.locator('#revisionHistoryList button').count()==2
    page.click('#reviseClose')
    page.locator('#reviseTextOpen').evaluate('b=>b.click()')
    assert page.locator('#revisionHistoryList button').count()==2
    page.click('#revisionHistoryClear')
    assert page.locator('#revisionHistory').is_hidden()
    assert page.evaluate('JSON.stringify(project)===original')
    browser.close()
    print('PASS: iterative revision history, restoring proposals, target isolation and explicit clearing')
