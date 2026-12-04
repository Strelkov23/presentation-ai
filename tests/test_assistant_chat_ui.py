"""Browser chat: explicit visible context, follow-up, plain text, no mutation."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.route('http://127.0.0.1:8765/',lambda route:route.fulfill(content_type='text/html',body=editor_html()))
    page.route('**/api/models',lambda route:route.fulfill(json={'models':['local:7b']}))
    requests=[]
    def chat(route):
        requests.append(route.request.post_data_json)
        route.fulfill(json={'answer':'<b>Ответ</b>'})
    page.route('**/api/chat',chat)
    page.goto('http://127.0.0.1:8765/')
    page.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),heading:'Экономика',body:'Выпуск 120 тонн.',notes:'Скрытые заметки'}]});selected=0;changed();window.before=JSON.stringify(project);
      document.getElementById('assistantChatOpen').click();
    }""")
    page.wait_for_function("!document.getElementById('assistantChatSend').disabled")
    page.fill('#assistantChatQuestion','Что такое выпуск?')
    page.click('#assistantChatSend')
    page.wait_for_function("document.getElementById('assistantChatLog').textContent.includes('<b>Ответ</b>')")
    assert requests[0]['context']=='' and requests[0]['history']==[]
    assert page.locator('#assistantChatLog b').count()==0
    assert page.input_value('#assistantChatContextScope')=='slide'
    page.check('#assistantChatContext')
    page.fill('#assistantChatQuestion','Уточни')
    page.click('#assistantChatSend')
    page.wait_for_function("document.getElementById('assistantChatLog').textContent.includes('Уточни')")
    assert 'Выпуск 120 тонн.' in requests[1]['context'] and 'Скрытые заметки' not in requests[1]['context']
    assert requests[1]['history']==[{'question':'Что такое выпуск?','answer':'<b>Ответ</b>'}]
    assert page.evaluate('JSON.stringify(project)===before')
    page.click('#assistantChatClear')
    assert page.locator('#assistantChatLog').inner_text()==''
    assert page.locator('#assistantChatThreads option').count()==2
    page.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[
        {...blank(),heading:'Экономика',body:'Выпуск 120 тонн.',notes:'Скрытые заметки'},
        {...blank(),layout:'free',heading:'Устаревший заголовок',notes:'Закрытые данные',elements:[
          {kind:'text',text:'Видимый тезис',x:10,y:10,w:60,h:20},
          {kind:'text',text:'Скрытый объект',x:10,y:40,w:60,h:20,hidden:true},
          {kind:'text',text:'Прозрачный объект',x:10,y:65,w:60,h:20,opacity:0}
        ]},
        {...blank(),layout:'free',heading:'Выводы',elements:[{kind:'text',text:'Выводы',x:10,y:10,w:60,h:20}]}
      ]});selected=0;window.before=JSON.stringify(project);
    }""")
    page.check('#assistantChatContext')
    page.select_option('#assistantChatContextScope','outline')
    preview=page.locator('#assistantChatContextPreview').text_content()
    assert preview=='Слайд 1:\nЭкономика\n\nСлайд 3:\nВыводы',preview
    page.fill('#assistantChatQuestion','Оцени структуру')
    page.click('#assistantChatSend')
    page.wait_for_function("document.getElementById('assistantChatLog').textContent.includes('Оцени структуру')")
    assert requests[2]['context']==preview
    page.select_option('#assistantChatContextScope','deck')
    preview=page.locator('#assistantChatContextPreview').text_content()
    assert 'Видимый тезис' in preview and 'Выпуск 120 тонн.' in preview
    assert all(v not in preview for v in ['Скрытые заметки','Скрытый объект','Прозрачный объект','Закрытые данные','Устаревший заголовок'])
    page.fill('#assistantChatQuestion','Оцени содержание')
    page.click('#assistantChatSend')
    page.wait_for_function("document.getElementById('assistantChatLog').textContent.includes('Оцени содержание')")
    assert requests[3]['context']==preview
    assert page.evaluate('JSON.stringify(project)===before')
    assert page.evaluate("""()=>assistantChatPresentationContext({slides:Array.from({length:10},()=>({...blank(),body:'X'.repeat(500)}))},0,'deck')===null""")
    page.click('#assistantChatClose')
    page.evaluate("document.getElementById('assistantChatOpen').click()")
    assert not page.locator('#assistantChatContext').is_checked()
    assert page.locator('#assistantChatContextScope').input_value()=='slide'
    # Close and reopen within the same JS task, before the queued native
    # close event runs. A new explicit context choice must not be reset later.
    page.evaluate("""()=>{
      const context=document.getElementById('assistantChatContext');
      context.checked=true;
      document.getElementById('assistantChatClose').click();
      document.getElementById('assistantChatOpen').click();
      if(context.checked)throw Error('Context consent survived close');
      context.click();
    }""")
    page.wait_for_timeout(100)
    assert page.locator('#assistantChatContext').is_checked()
    page.uncheck('#assistantChatContext')
    page.fill('#assistantChatQuestion','Сократи текст')
    assert page.locator('#assistantChatRevise').is_enabled()
    page.click('#assistantChatRevise')
    assert page.locator('#assistantChatDialog').is_hidden()
    assert page.locator('#reviseInstruction').input_value()=='Сократи текст'
    assert page.locator('#reviseField').input_value()=='body'
    assert page.evaluate('JSON.stringify(project)===before')
    assert len(requests)==4
    page.click('#reviseClose')
    page.evaluate("""()=>{
      selected=1;refresh();
      window.studioLayerSelection=()=>[0];
      document.getElementById('assistantChatOpen').click();
    }""")
    page.fill('#assistantChatQuestion','Уточни тезис')
    page.click('#assistantChatRevise')
    assert page.locator('#reviseField').input_value()=='object:0'
    assert page.locator('#reviseInstruction').input_value()=='Уточни тезис'
    assert page.evaluate('JSON.stringify(project)===before')
    assert len(requests)==4
    page.click('#reviseClose')
    browser.close()
    print('PASS: assistant dialogue, follow-up, explicit slide context, no project mutation')
