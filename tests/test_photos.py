from pathlib import Path
from playwright.sync_api import sync_playwright
from io import BytesIO
from zipfile import ZipFile
from lxml import etree
from PIL import Image
import base64,re
p=Path(__file__).resolve().parents[1];s=(p/'index.html').read_text()
s=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+ (p/m[1]).read_text().replace('</script','<\\/script')+'</script>',s)
def image(color):
 f=BytesIO();Image.new('RGBA',(240,120),color).save(f,format='PNG');return f.getvalue()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.on('dialog',lambda d:d.accept());page.set_content(s)
 page.click('[data-tool=upload]');page.locator('#quickPhoto').evaluate('n=>n.click()');page.locator('#freePhotoFile').set_input_files({'name':'transparent.png','mimeType':'image/png','buffer':image((50,80,120,100))})
 page.wait_for_function("slide().layout==='free' && slide().elements.length===1")
 assert page.evaluate('project.slides.length')==5
 assert page.evaluate('project.slides[0].layout')=='title'
 assert page.evaluate('slide().elements[0].image.startsWith("data:image/png")')
 assert page.locator('#stage .freephoto').count()==1
 page.fill('#photoAlt','Схема исследования');page.locator('#photoAlt').dispatch_event('change');assert page.evaluate('slide().elements[0].alt')=='Схема исследования'
 page.locator('#elementOpacity').fill('65');page.locator('#elementOpacity').dispatch_event('change');assert page.evaluate('slide().elements[0].opacity')==65
 page.locator('#elementX').fill('15');page.locator('#elementX').dispatch_event('change');assert page.evaluate('slide().elements[0].x')==15
 node=page.locator('#stage .freeobj.photo');r=node.bounding_box();page.mouse.move(r['x']+r['width']/2,r['y']+r['height']/2);page.mouse.down();page.mouse.move(r['x']+r['width']/2+45,r['y']+r['height']/2+30,steps=6);page.mouse.up();assert page.evaluate('slide().elements[0].x')>15
 page.click('#duplicateObjects');assert page.evaluate('slide().elements.length')==2
 page.click('#undo');assert page.evaluate('slide().elements.length')==1
 page.click('#redo');assert page.evaluate('slide().elements.length')==2
 page.evaluate("elementIndex=0; syncFree()")
 page.locator('#elementSelect').select_option('0');page.locator('#replacePhoto').evaluate('n=>n.click()');page.locator('#freePhotoFile').set_input_files({'name':'new.png','mimeType':'image/png','buffer':image((200,30,60,255))})
 page.wait_for_function("slide().elements[0].alt==='new.png'")
 assert page.evaluate('slide().elements[0].image.startsWith("data:image/jpeg")')
 assert page.evaluate('slide().elements[0].x')!=None
 assert page.evaluate('validate(JSON.parse(JSON.stringify(project))).slides[1].elements.length')==2
 assert page.evaluate("validElements([{kind:'photo',image:'https://example.com/a.png'}]).length") == 0
 page.evaluate('async()=>{window.result=await makePptx().write({outputType:"base64"})}')
 with ZipFile(BytesIO(base64.b64decode(page.evaluate('window.result')))) as z:
  x=etree.fromstring(z.read('ppt/slides/slide2.xml'));ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
  assert len(x.xpath('//p:pic',namespaces=ns))==2
  assert x.xpath('//a:alphaModFix[@amt="65000"]',namespaces=ns)
  assert len([n for n in z.namelist() if n.startswith('ppt/media/') and not n.endswith('/')])>=2
 assert not errors,errors
 print('PASS: image import, transparency, preserved slide, alt, coordinates, duplication, undo/redo, replacement, JSON validation and editable PPTX pictures');b.close()
