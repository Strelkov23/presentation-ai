from pathlib import Path
import base64, io, re
from PIL import Image
from playwright.sync_api import sync_playwright
from pptx import Presentation
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
im=Image.new('RGB',(120,60),'red')
im.paste('blue',(60,0,120,60))
buf=io.BytesIO();im.save(buf,format='PNG');original='data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    p.evaluate("""data=>{project=validate({theme:themes[0],slides:[{...blank(),layout:'free',elements:[{kind:'photo',x:10,y:10,w:60,h:60,image:data}]}]});selected=0;changed()}""",original)
    p.locator('#photoEditOpen').evaluate('e=>e.click()')
    p.wait_for_function("!document.getElementById('photoEditApply').disabled")
    p.select_option('#photoRotation','90')
    assert p.evaluate("photoEditPreview.width===500&&photoEditPreview.height===1000")
    p.click('#photoEditApply')
    rotated=p.evaluate('slide().elements[0].image')
    assert p.evaluate('slide().elements[0].original')==original
    img=Image.open(io.BytesIO(base64.b64decode(rotated.split(',')[1])))
    assert img.size==(500,1000)
    assert img.getpixel((250,150))[:3]==(255,0,0)
    assert img.getpixel((250,850))[:3]==(0,0,255)
    p.locator('#photoEditOpen').evaluate('e=>e.click()')
    p.wait_for_function("!document.getElementById('photoEditApply').disabled")
    p.select_option('#photoEditBase','current')
    p.wait_for_function("!document.getElementById('photoEditApply').disabled")
    p.select_option('#photoMirror','vertical')
    p.click('#photoEditApply')
    edited=p.evaluate('slide().elements[0].image')
    img=Image.open(io.BytesIO(base64.b64decode(edited.split(',')[1])))
    assert img.getpixel((250,150))[:3]==(0,0,255)
    assert p.evaluate('slide().elements[0].original')==original
    ppt=Presentation(io.BytesIO(base64.b64decode(p.evaluate('async()=>await makePptx().write({outputType:"base64"})'))))
    assert any(sh.shape_type==13 for sh in ppt.slides[0].shapes)
    p.click('#undo')
    assert p.evaluate('slide().elements[0].image')==rotated
    p.locator('#photoEditOpen').evaluate('e=>e.click()')
    p.wait_for_function("!document.getElementById('photoEditReset').disabled")
    p.click('#photoEditReset')
    assert p.evaluate('slide().elements[0].image')==original
    b.close()
    print('PASS: rotate, mirror, cumulative photo editing, original recovery, undo and PPTX')
