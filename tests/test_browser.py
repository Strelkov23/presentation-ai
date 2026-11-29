from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
p=Path(__file__).resolve().parents[1]
from browser_harness import editor_html
s=editor_html()
# Standalone HTML is generated in memory for the browser test.
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1400,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.on('dialog',lambda d:d.accept());page.set_content(s,wait_until='load');page.wait_for_timeout(300)
 assert page.locator('#themes .theme').count()==page.evaluate('themes.length'),errors
 original=page.evaluate('JSON.parse(JSON.stringify(slide()))');page.select_option('#layout','free');base=page.locator('#stage .freeobj').count();assert base>=3
 assert page.evaluate('slide().layout')=='free';assert all(not original[k] or original[k] in page.evaluate('slide().elements.filter(o=>o.kind===\"text\").map(o=>o.text)') for k in ('heading','body','kicker','source'))
 page.click('#addRect');page.fill('#elementX','24');page.locator('#elementX').press('Tab');page.fill('#elementW','20');page.locator('#elementW').press('Tab');page.click('#addEllipse');page.fill('#elementY','50');page.locator('#elementY').press('Tab');page.click('#addText');page.fill('#elementText','Проверка свободного текста');page.locator('#elementText').press('Tab');assert page.locator('#stage .freeobj').count()==base+3
 node=page.locator('#stage .freeobj').last;node.scroll_into_view_if_needed();box=node.bounding_box();x=page.evaluate('slide().elements.at(-1).x');page.mouse.move(box['x']+8,box['y']+8);page.mouse.down();page.mouse.move(box['x']+48,box['y']+18,steps=6);page.mouse.up();assert page.evaluate('slide().elements.at(-1).x')>x;page.click('#undo');assert page.evaluate('slide().elements.at(-1).x')==x;page.click('#redo');assert page.locator('#stage .freeobj').count()==base+3
 page.locator('#thumbs .thumb').nth(1).click();page.fill('#source','');page.fill('#body','2025 | 42\n2026 | 54');page.click('#autoLayout');assert page.input_value('#layout')=='chart';page.click('#audit');assert 'Не указан источник' in page.locator('#auditResults').inner_text();page.click('#auditClose')
 page.evaluate("async()=>{const a=await makePptx().write({outputType:'base64'});window.result=a}");import base64;Path('/tmp/test04.pptx').write_bytes(base64.b64decode(page.evaluate('window.result')));r=Presentation('/tmp/test04.pptx');assert len(r.slides)==4;assert any(getattr(sh,'text','')=='Проверка свободного текста' for sh in r.slides[0].shapes);assert any(sh.auto_shape_type==9 for sh in r.slides[0].shapes if sh.shape_type==1)
 obj=page.evaluate('validate(JSON.parse(JSON.stringify(project)))');assert len(obj['slides'][0]['elements'])==base+3;assert obj['version']==4
 page.set_viewport_size({'width':390,'height':850});page.locator('#thumbs .thumb').first.click();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+2');assert not errors,errors
 print('PASS: themes, free elements, numeric geometry, undo/redo, auto layout, audit, PPTX with editable text/ellipse, JSON v4, mobile width, JS errors');b.close()
