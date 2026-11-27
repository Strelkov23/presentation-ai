from pathlib import Path
from playwright.sync_api import sync_playwright
from io import BytesIO
from zipfile import ZipFile
from lxml import etree
import base64,re
p=Path(__file__).resolve().parents[1];s=(p/'index.html').read_text()
s=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+ (p/m[1]).read_text().replace('</script','<\\/script')+'</script>',s)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.set_content(s)
 page.click('[data-tool=elements]');page.click('[data-add=text]')
 page.select_option('#elementFontFace','Georgia');page.select_option('#elementAlign','center');page.check('#elementItalic');page.check('#elementUnderline');page.locator('#elementOpacity').fill('45');page.locator('#elementOpacity').dispatch_event('change')
 assert page.evaluate('slide().elements.at(-1).opacity')==45
 assert page.evaluate('slide().elements.at(-1).italic && slide().elements.at(-1).underline')
 assert page.locator('#stage .freeobj.text').last.evaluate("n=>getComputedStyle(n).color")=='rgba(255, 255, 255, 0.45)' or page.locator('#stage .freeobj.text').last.evaluate("n=>getComputedStyle(n).color").endswith(', 0.45)')
 assert page.locator('#stage .freeobj.text').last.evaluate('n=>getComputedStyle(n).textAlign')=='center'
 assert page.evaluate('validate(JSON.parse(JSON.stringify(project))).slides[0].elements.at(-1).fontFace')=='Georgia'
 page.click('#undo');assert page.evaluate('slide().elements.at(-1).opacity')==100
 page.click('#redo');assert page.evaluate('slide().elements.at(-1).opacity')==45
 page.click('[data-add=rect]');page.select_option('#elementShadow','strong');page.locator('#elementOpacity').fill('65');page.locator('#elementOpacity').dispatch_event('change')
 assert page.locator('#stage .freeobj.rect').last.evaluate('n=>getComputedStyle(n).boxShadow')!='none'
 page.click('[data-add=triangle]');page.select_option('#elementShadow','soft');assert page.locator('#stage .freeobj.triangle').last.evaluate('n=>getComputedStyle(n).filter').startswith('drop-shadow')
 page.evaluate('async()=>{window.result=await makePptx().write({outputType:"base64"})}')
 with ZipFile(BytesIO(base64.b64decode(page.evaluate('window.result')))) as z:
  x=etree.fromstring(z.read('ppt/slides/slide1.xml'));ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
  assert x.xpath('//a:rPr[@i="1"][@u="sng"]',namespaces=ns)
  assert x.xpath('//a:latin[@typeface="Georgia"]',namespaces=ns)
  assert x.xpath('//a:pPr[@algn="ctr"]',namespaces=ns)
  assert x.xpath('//a:alpha[@val="45000"]',namespaces=ns)
  assert x.xpath('//a:alpha[@val="65000"]',namespaces=ns)
  assert len(x.xpath('//a:outerShdw',namespaces=ns))==2
 page.click('#resetEffects');assert page.evaluate('slide().elements.at(-1).shadow')=='none'
 assert page.evaluate("validElements([{kind:'text',opacity:-5,align:'bad',shadow:'bad'}])[0].opacity") == 0
 assert page.evaluate("validElements([{kind:'text'}])[0].opacity") == 100
 assert not errors,errors
 print('PASS: opacity, text styles, per-object font, alignment, shadows, reset, undo/redo, validation, native PPTX XML');b.close()
