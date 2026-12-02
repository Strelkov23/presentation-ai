"""Live public-source workflow; no mocked API or inference."""
import base64
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
OUT=Path('source-real')
OUT.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chromium',headless=True,args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('dialog',lambda d:d.accept())
    try:
        p.goto('http://127.0.0.1:8765/',wait_until='load')
        p.evaluate('simplifyPublicStudio()')
        p.evaluate('window.sourceImageDiagnostics=[];PresentationOpenSources.onDiagnostic=d=>sourceImageDiagnostics.push(d)')
        p.click('#generate')
        p.fill('#topic','Эйфелева башня')
        p.select_option('#count','5')
        for panel in ('#createSources','#createPublicSources'):
            if not p.locator(panel).evaluate('(el)=>el.open'):
                p.locator(panel+' > summary').click()
        p.check('#sourceArticleImage')
        p.click('#sourceDeckNow')
        p.wait_for_function("""()=>document.getElementById('gen').hidden||document.getElementById('aimsg').textContent.startsWith('Не удалось собрать конспект:')""",timeout=180000)
        assert p.locator('#gen').is_hidden(),p.locator('#aimsg').text_content()
        deck=p.evaluate('project')
        assert len(deck['slides'])==5,len(deck['slides'])
        assert all('curid=' in s['source'] and 'CC BY-SA' in s['notes'] for s in deck['slides'])
        illustrated=[s for s in deck['slides'] if s['image'] or any(e['kind']=='photo' for e in s['elements'])]
        (OUT/'deck.json').write_text(json.dumps(deck,ensure_ascii=False,indent=2),encoding='utf-8')
        for i in range(len(deck['slides'])):
            p.evaluate('i=>{selected=i;refresh()}',i)
            p.locator('#stage').screenshot(path=str(OUT/f'slide-{i+1}.png'))
        file=OUT/'generated.pptx'
        file.write_bytes(base64.b64decode(p.evaluate("async()=>await makePptx().write({outputType:'base64'})")))
        assert len(Presentation(file).slides)==5
        assert not errors,errors
        print('PASS: live Wikipedia source, five slides and editable PowerPoint')
        assert illustrated,'No eligible illustration embedded; live text generation passed'
        assert all('Страница файла:' in s['notes'] and 'Автор:' in s['notes'] and 'Лицензия:' in s['notes'] for s in illustrated)
        print('PASS: live Wikimedia Commons photo with attribution')
    finally:
        diagnostics=p.evaluate('window.sourceImageDiagnostics||[]')
        (OUT/'image-diagnostics.json').write_text(json.dumps(diagnostics,ensure_ascii=False,indent=2),encoding='utf-8')
        for item in diagnostics:
            print('Source image:',json.dumps(item,ensure_ascii=False),flush=True)
        p.screenshot(path=str(OUT/'final.png'))
        (OUT/'status.txt').write_text(p.locator('#aimsg').text_content() or '',encoding='utf-8')
        browser.close()
