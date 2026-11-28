from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
from pptx import Presentation
import base64,io,re
root=Path(__file__).resolve().parents[1]
buf=io.BytesIO();Image.new('RGB',(480,320),'#3a8b99').save(buf,format='JPEG');data='data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.on('dialog',lambda d:d.accept())
    p.set_content(html)
    p.click('#generate')
    p.select_option('#creationImages','library')
    p.evaluate("""img=>{window.creationLibraryAssets=async()=>[{id:'1',name:'Природа',tags:'лес природа',credit:'Архив',data:img}];window.before=JSON.stringify(project);window.sample=validate({theme:themes[0],slides:[{...blank(),heading:'Природа',body:'Лес и растения',source:'Архив',notes:'Доклад'}]});window.pending=commitPrepared({deck:sample,report:''},'Тест')}""",data)
    p.wait_for_function("!document.getElementById('creationImageAccept').disabled")
    sel=p.locator('.creationImageLayout')
    labels=sel.locator('option').all_text_contents()
    assert len(labels)>=3,labels
    i=next(i for i,v in enumerate(labels) if 'Редакционная' in v or 'Панорама' in v)
    sel.select_option(str(i))
    assert p.evaluate('JSON.stringify(project)===before')
    p.click('#creationImageAccept')
    p.wait_for_function("document.getElementById('gen').hidden")
    out=p.evaluate('project.slides[0]')
    assert out['layout']=='free' and out['body']=='Лес и растения' and out['notes']=='Доклад' and out['source']=='Архив',out
    assert any(o['kind']=='photo' and o['image']==data for o in out['elements'])
    raw=p.evaluate("async()=>await makePptx().write({outputType:'base64'})")
    deck=Presentation(io.BytesIO(base64.b64decode(raw)))
    assert any(s.shape_type==13 for s in deck.slides[0].shapes)
    assert any('Лес и растения' in getattr(s,'text','') for s in deck.slides[0].shapes)
    p.click('#undo')
    assert p.evaluate('JSON.stringify(project)===before')
    b.close()
    print('PASS: independent photo layouts, native editable text and image, undo')
