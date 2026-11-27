from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
import base64, json
p=Path(__file__).resolve().parents[1];s=(p/'index.html').read_text()
for f in ['vendor/pptxgen.bundle.js','app.js','free.js','library.js','ai.js','documents.js','design.js','visuals.js']:
 s=s.replace(f'<script src="{f}"></script>', '<script>'+ (p/f).read_text().replace('</script','<\\/script')+'</script>')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.set_content(s)
 page.select_option('#layout','free')
 page.evaluate('''()=>{slide().elements=validElements([{kind:'rect',x:10,y:15,w:10,h:10,color:'#aabbcc'},{kind:'ellipse',x:35,y:35,w:10,h:10,color:'#ffaa00'},{kind:'text',x:75,y:65,w:10,h:10,text:'Тест',color:'#ffffff'}]);changed()}''')
 node=lambda i:page.locator(f'#stage [data-element="{i}"]')
 node(0).click();node(1).click(modifiers=['Shift']);assert page.locator('#stage .multi-active').count()==2
 page.locator('[data-align=top]').click();assert page.evaluate('slide().elements.slice(0,2).map(o=>o.y)')==[15,15]
 page.click('#groupObjects');g=page.evaluate('slide().elements[0].group');assert g and g==page.evaluate('slide().elements[1].group')
 node(2).click();node(0).click();assert page.locator('#stage .multi-active').count()==2
 page.uncheck('#snapObjects');r=node(0).bounding_box();page.mouse.move(r['x']+8,r['y']+8);page.mouse.down();page.mouse.move(r['x']+40,r['y']+25,steps=6);page.mouse.up();assert page.evaluate('slide().elements[0].x>10 && Math.abs(slide().elements[1].x-slide().elements[0].x-25)<.02')
 page.click('#duplicateObjects');assert page.evaluate('slide().elements.length')==5;assert page.evaluate('slide().elements[3].group===slide().elements[4].group && slide().elements[3].group!==slide().elements[0].group')
 page.click('#undo');assert page.evaluate('slide().elements.length')==3
 page.select_option('#elementSelect','0');page.click('#ungroupObjects');assert page.evaluate('slide().elements.slice(0,2).every(o=>!o.group)')
 page.click('#selectAllObjects');page.locator('[data-align=spreadX]').click();assert page.evaluate('Math.abs(2*slide().elements[1].x-slide().elements[0].x-slide().elements[2].x)<.02')
 page.select_option('#elementSelect','0');page.check('#snapObjects');page.evaluate('''()=>{slide().elements[0].x=10;slide().elements[0].y=10;slide().elements[1].x=30;slide().elements[1].y=30;changed()}''');r=node(0).bounding_box();st=page.locator('#stage .slide').bounding_box();page.mouse.move(r['x']+8,r['y']+8);page.mouse.down();page.mouse.move(r['x']+8+st['width']*.2-3,r['y']+8,steps=6);assert page.locator('#stage .guide-line.vertical').count()==1;page.mouse.up();assert abs(page.evaluate('slide().elements[0].x')-30)<.02
 page.keyboard.press('ArrowDown');assert page.evaluate('slide().elements[0].y')==10.25
 page.click('#selectAllObjects');page.click('#groupObjects');assert page.evaluate('validate(JSON.parse(JSON.stringify(project))).slides[0].elements.every(o=>o.group)')
 page.evaluate('async()=>{window.result=await makePptx().write({outputType:"base64"})}');Path('/tmp/test09.pptx').write_bytes(base64.b64decode(page.evaluate('window.result')));ppt=Presentation('/tmp/test09.pptx');assert len(ppt.slides[0].shapes)==3
 page.click('#elementDelete');assert page.evaluate('slide().elements.length')==0;page.click('#undo');assert page.evaluate('slide().elements.length')==3
 assert not errors,errors
 print('PASS: multi-select, align, group drag, duplicate, undo, ungroup, distribute, snap guides, nudge, group serialization, editable PPTX, delete/restore');b.close()
