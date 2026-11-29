"""Offline Template V2 data adapter: preserved content and native PPTX."""
import base64, io, json
from playwright.sync_api import sync_playwright
from pptx import Presentation
from browser_harness import editor_html

def text_slot(x,y,w,h,size,limit=500):
    return {'type':'text','position':{'x':x,'y':y},'size':{'width':w,'height':h},
            'font':{'size':size,'family':'External font','color':'#ff0000'},
            'alignment':{'horizontal':'left'},'decorative':False,'max_length':limit,
            'runs':[{'text':'DEMO 999'}]}
fixture={'layouts':[{'id':'two-column','components':[
    {'position':{'x':80,'y':100},'elements':[text_slot(0,0,1100,115,48)]},
    {'position':{'x':80,'y':245},'elements':[{'type':'group','children':[
      text_slot(0,0,510,260,30),text_slot(590,0,510,260,30)]}]},
    {'elements':[{'type':'image','data':'https://example.invalid/never-load.png'}]}]}]}
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    external=[]
    page.on('request',lambda r:external.append(r.url) if 'example.invalid' in r.url else None)
    page.set_content(editor_html())
    page.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),heading:'Экономика',body:'Выпуск 42 тонны.\\nРост +5%.',source:'Учебные данные',notes:'Доклад'}]});
      selected=0;changed();window.before=JSON.stringify(project);
      document.getElementById('templateGeometryOpen').click();
    }""")
    page.locator('#templateGeometryFile').set_input_files({'name':'template.json','mimeType':'application/json','buffer':json.dumps(fixture).encode()})
    page.wait_for_function("document.querySelectorAll('[data-template-geometry]').length===1")
    page.click('[data-template-geometry="0"]')
    assert page.evaluate('JSON.stringify(project)===before')
    page.click('#templateGeometryApply')
    assert page.evaluate("""()=>slide().layout==='free'&&slide().notes==='Доклад'&&slide().source==='Учебные данные'&&!JSON.stringify(project).includes('DEMO 999')&&!JSON.stringify(project).includes('example.invalid')""")
    raw=base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'))
    ppt=Presentation(io.BytesIO(raw))
    texts=[getattr(sh,'text','') for sh in ppt.slides[0].shapes]
    assert all(v in texts for v in ['Экономика','Выпуск 42 тонны.','Рост +5%.','Учебные данные']),texts
    page.click('#undo')
    assert page.evaluate('JSON.stringify(project)===before')
    assert not external,external
    page.evaluate("document.getElementById('templateGeometryOpen').click()")
    fixture['layouts'][0]['components'][1]['elements'][0]['children'][0]['max_length']=2
    page.locator('#templateGeometryFile').set_input_files({'name':'short.json','mimeType':'application/json','buffer':json.dumps(fixture).encode()})
    page.wait_for_function("document.getElementById('templateGeometryStatus').textContent.includes('Совместимых вариантов: 0')")
    assert page.locator('#templateGeometryApply').is_disabled()
    assert page.evaluate('JSON.stringify(project)===before')
    browser.close()
    print('PASS: Template V2 geometry import, native editable text, limits, no external assets, undo')
