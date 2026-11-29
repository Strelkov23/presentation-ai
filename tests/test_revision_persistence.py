"""Real browser storage across reload; only explicit opt-in and target-matched history."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    html=editor_html()
    page.route('https://slides.example.test/**',lambda route:route.fulfill(status=200,content_type='text/html',body=html))
    page.goto('https://slides.example.test/')
    page.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),heading:'Тема',body:'Рост +5%.',notes:'СЕКРЕТНЫЕ ЗАМЕТКИ',source:'Источник'}]});
      selected=0;changed();
    }""")
    def open_editor():
        page.evaluate("""()=>{
          window.PresentationHostedAI={enabled:true,revise:async()=>({text:'Выпуск вырос на +5%.'})};
          document.getElementById('reviseTextOpen').click();
        }""")
    page.on('dialog',lambda dialog:dialog.accept())
    open_editor()
    page.fill('#reviseInstruction','Уточни')
    page.click('#reviseRun')
    assert page.locator('#revisionHistoryList button').count()==1
    assert page.evaluate("localStorage.getItem('presentation-ai-revision-history-v1')===null")
    page.check('#revisionRemember')
    page.wait_for_function("""()=>JSON.parse(localStorage.getItem('presentation-ai-revision-history-v1')).threads.length===1""")
    assert page.evaluate("""()=>{
      const raw=localStorage.getItem('presentation-ai-revision-history-v1'),d=JSON.parse(raw);
      return !raw.includes('СЕКРЕТНЫЕ ЗАМЕТКИ')&&d.threads[0].key.length===64&&d.threads[0].rows[0].answer==='Выпуск вырос на +5%.';
    }""")
    page.reload()
    open_editor()
    page.wait_for_function("document.querySelectorAll('#revisionHistoryList button').length===1")
    assert page.input_value('#reviseNew')=='Выпуск вырос на +5%.'
    page.select_option('#reviseField','heading')
    assert page.locator('#revisionHistory').is_hidden()
    page.select_option('#reviseField','body')
    page.wait_for_function("document.querySelectorAll('#revisionHistoryList button').length===1")
    page.click('#revisionClearAll')
    assert page.locator('#revisionHistory').is_hidden()
    assert page.evaluate("JSON.parse(localStorage.getItem('presentation-ai-revision-history-v1')).threads.length===0")
    page.uncheck('#revisionRemember')
    assert page.evaluate("localStorage.getItem('presentation-ai-revision-history-v1')===null")
    browser.close()
    print('PASS: opt-in persistence, reload, digest scoping, no project data, clear and opt-out')
