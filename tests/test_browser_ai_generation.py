"""Browser AI UI and structured generation; a fake completion is not a GPU test."""
import json
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('dialog',lambda d:d.accept())
    page.set_content(editor_html())
    result=page.evaluate("""async()=>{
      let i=0;
      const ai=window.PresentationBrowserAI;
      const deck=await ai.buildDeck({topic:'Тема',count:5,material:'Проверяемый фрагмент материала.'},async(prompt,n)=>JSON.stringify({slides:Array.from({length:n},()=>({heading:'Тезис '+(++i),body:'Содержимое '+i,quote:i===1?'Проверяемый фрагмент':'Неизвестная цитата'}))}));
      return {deck,parts:ai.splitMaterial('x '.repeat(4000),4),id:ai.modelId('1.5b',false)};
    }""")
    assert len(result['deck']['slides'])==5
    assert 'Проверяемый фрагмент' in result['deck']['slides'][1]['source']
    assert result['deck']['slides'][2]['source']==''
    assert all(len(s)<=2500 for s in result['parts'])
    assert result['id']=='Qwen2.5-1.5B-Instruct-q4f32_1-MLC'
    page.evaluate("""()=>{window.PresentationBrowserAI.generate=async(r,progress,active)=>{
      if(!active())throw Error('stale');progress('test progress');
      return {slides:Array.from({length:r.count},(_,i)=>({heading:i?'Тезис '+i:r.topic,layout:i?'body':'title',body:i?'Описание '+i:''})),warning:'Тестовый черновик'};
    }}""")
    page.click('#generate')
    page.select_option('#genmode','browser')
    assert page.locator('#browserModelFields').is_visible()
    assert not page.locator('#localModelFields').is_visible()
    page.select_option('#browserModel','3b')
    page.select_option('#count','5')
    page.fill('#topic','Браузерная генерация')
    page.click('#makeai')
    page.wait_for_function("project.slides[0].heading==='Браузерная генерация'")
    assert page.evaluate('project.slides.length')==5
    page.click('#undo')
    assert page.evaluate('project.slides.length')==4
    assert not errors,errors
    browser.close()
    print('PASS: browser model UI, exact count, source quote checks and undo; inference mocked')
