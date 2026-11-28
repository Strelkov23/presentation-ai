"""Model discovery, choice, error handling and preservation of the live deck."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

html = editor_html({'ai.js': lambda js: js.replace(
    "const local=location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname);",
    'const local=true;')})
html = html.replace('<script>', '''<script>
window.modelsFixture=['qwen:local','llama:local'];
window.sent=[];
window.fetch=async (url,options)=>{
 if(url==='/api/models'){
   if(window.modelsFixture==='bad')return {ok:true,json:async()=>{throw Error('bad JSON')}};
   if(window.modelsFixture==='offline')throw new TypeError('network');
   return {ok:true,json:async()=>({models:window.modelsFixture})};
 }
 window.sent.push(JSON.parse(options.body));
 return {ok:true,json:async()=>({slides:[{heading:'Проверка модели',layout:'title'},{heading:'Результат',body:'Текст'}]})};
};
</script><script>''',1)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('dialog',lambda d:d.accept())
    page.set_content(html)
    page.click('#generate')
    page.select_option('#genmode','ai')
    page.fill('#topic','Тема')
    page.click('#makeai')
    page.wait_for_function("document.getElementById('aimodel').options.length===3")
    assert page.input_value('#aimodel')==''
    assert page.evaluate('window.sent.length')==0
    assert page.evaluate('project.slides.length')==4
    page.select_option('#aimodel','llama:local')
    page.click('#loadmodels')
    page.wait_for_function("!document.getElementById('loadmodels').disabled")
    assert page.input_value('#aimodel')=='llama:local'
    for fixture,expected in [('bad','некорректный ответ'),('offline','Нет связи')]:
        page.evaluate('f=>window.modelsFixture=f',fixture)
        page.click('#loadmodels')
        page.wait_for_function("!document.getElementById('loadmodels').disabled")
        assert expected in page.locator('#aimsg').inner_text()
        assert page.input_value('#aimodel')=='llama:local'
    page.evaluate("window.modelsFixture=['qwen:local','llama:local']")
    page.click('#makeai')
    page.wait_for_function("project.slides[0].heading==='Проверка модели'")
    assert page.evaluate('window.sent[0].model')=='llama:local'
    assert not errors,errors
    browser.close()
    print('PASS: discover multiple models, explicit choice, refresh, network diagnostics and generation')
