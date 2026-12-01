"""Real browser inference on a static copy of the site. No mock engine or Ollama."""
import base64
import json
import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
OUT=Path('browser-real')
OUT.mkdir(exist_ok=True)
URL='http://127.0.0.1:8765/'
MODEL=os.environ.get('BROWSER_TEST_MODEL','1.5b')
with sync_playwright() as pw:
    args=['--disable-dev-shm-usage','--no-sandbox']
    if MODEL=='cpu':
        args+=['--disable-gpu']
    else:
        args+=['--enable-unsafe-webgpu','--enable-unsafe-swiftshader',
               '--use-angle=swiftshader','--use-webgpu-adapter=swiftshader']
    browser=pw.chromium.launch(channel='chromium',headless=True,args=args)
    p=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    console=[]
    dialogs=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('console',lambda m: console.append(m.text[:1000]))
    p.on('dialog',lambda d:(dialogs.append(d.message),d.accept()))
    try:
        p.goto(URL,wait_until='load')
        adapter=p.evaluate("""async()=>{
          const a=await navigator.gpu?.requestAdapter();
          return a?{available:true,features:[...a.features],info:a.info?.description||''}:{available:false};
        }""")
        (OUT/'adapter.json').write_text(json.dumps(adapter,ensure_ascii=False),encoding='utf-8')
        model=MODEL
        print('Backend under test:',model,'Adapter:',adapter,flush=True)
        if model!='cpu':
            assert adapter['available'],'No WebGPU adapter on this runner'
        p.evaluate('simplifyPublicStudio()')
        p.click('#generate')
        p.fill('#topic','Госплан')
        p.select_option('#count','5')
        p.locator('#browserModel').evaluate('(el,value)=>{el.value=value;el.dispatchEvent(new Event("change",{bubbles:true}))}',model)
        p.click('#createStyleDetails > summary')
        p.select_option('#quickStyle','science')
        p.screenshot(path=str(OUT/'creator.png'))
        p.evaluate("window.testInferenceResponses=[];PresentationBrowserAI.onDiagnostic=d=>window.testInferenceResponses.push(d)")
        p.click('#makeai')
        deadline=time.monotonic()+1800
        previous=None
        while time.monotonic()<deadline:
            state=p.evaluate("""()=>({closed:document.getElementById('gen').hidden,status:document.getElementById('aimsg').textContent})""")
            if state['status']!=previous:
                print('Browser status:',state['status'],flush=True)
                previous=state['status']
            if state['closed'] or state['status'].startswith('Не удалось создать презентацию:'):
                break
            p.wait_for_timeout(5000)
        else:
            raise TimeoutError('Browser inference timeout; last status: '+str(previous))
        if not p.locator('#gen').is_hidden():
            raise RuntimeError(p.locator('#aimsg').text_content() or 'Generation stopped')
        deck=p.evaluate('project')
        assert len(deck['slides'])==5
        assert deck['slides'][0]['heading']=='Госплан'
        assert all(s['heading'].strip() and s['body'].strip() for s in deck['slides'][1:])
        assert len({s['heading'].casefold() for s in deck['slides']})==5
        (OUT/'deck.json').write_text(json.dumps(deck,ensure_ascii=False,indent=2),encoding='utf-8')
        for i in range(5):
            p.evaluate('i=>{selected=i;refresh()}',i)
            p.locator('#stage').screenshot(path=str(OUT/f'slide-{i+1}.png'))
        encoded=p.evaluate("async()=>await makePptx().write({outputType:'base64'})")
        file=OUT/'generated.pptx'
        file.write_bytes(base64.b64decode(encoded))
        assert len(Presentation(file).slides)==5
        assert not errors,errors
        print(f'PASS: genuine browser inference ({model}), five distinct slides and PowerPoint export')
    finally:
        try:
            responses=p.evaluate('window.testInferenceResponses||[]')
            (OUT/'model-responses.json').write_text(json.dumps(responses,ensure_ascii=False,indent=2),encoding='utf-8')
            for response in responses:
                print('Model response:',json.dumps(response,ensure_ascii=False)[:2400],flush=True)
            p.screenshot(path=str(OUT/'final.png'))
            (OUT/'status.txt').write_text(p.locator('#aimsg').text_content() or '',encoding='utf-8')
        except Exception as e:
            console.append(str(e))
        (OUT/'browser-log.json').write_text(json.dumps({'errors':errors,'console':console[-500:],'dialogs':dialogs},ensure_ascii=False,indent=2),encoding='utf-8')
        browser.close()
