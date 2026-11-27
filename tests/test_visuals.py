from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
from io import BytesIO
import base64
p=Path(__file__).resolve().parents[1];s=(p/'index.html').read_text()
for f in ['vendor/pptxgen.bundle.js','app.js','free.js','library.js','ai.js','documents.js','design.js','visuals.js']:
 s=s.replace(f'<script src="{f}"></script>', '<script>'+ (p/f).read_text().replace('</script','<\\/script')+'</script>')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.set_content(s)
 page.click('[data-tool=elements]');assert page.locator('[data-visual]').count()==8
 page.fill('#visualSearch','матрица');assert page.locator('[data-visual]').count()==1
 page.click('[data-visual=matrix]');assert page.evaluate('project.slides.length')==5 and page.evaluate('slide().layout')=='free'
 assert page.evaluate('slide().elements.length')==14
 assert page.evaluate('slide().elements.filter(o=>o.group).length')==12
 page.click('#undo');assert page.evaluate('project.slides.length')==4
 page.click('#redo');assert page.evaluate('project.slides.length')==5
 page.fill('#visualSearch','')
 for k in ['triangle','diamond','hexagon','chevron','rightArrow','pentagon','roundRect']:
  page.click(f'[data-add={k}]')
 assert page.evaluate('slide().elements.length')==21
 assert page.evaluate('validate(JSON.parse(JSON.stringify(project))).slides[1].elements.length')==21
 page.evaluate('async()=>{window.result=await makePptx().write({outputType:"base64"})}')
 ppt=Presentation(BytesIO(base64.b64decode(page.evaluate('window.result'))));assert len(ppt.slides)==5
 actual=[sh.auto_shape_type for sh in ppt.slides[1].shapes if sh.shape_type==1]; assert len(set(actual))>=8,actual
 for id in ['process','timeline','compare','hierarchy','metrics','cycle','pyramid']:
  page.click(f'[data-visual={id}]');assert page.evaluate('slide().elements.every(o=>o.x+o.w<=100.001&&o.y+o.h<=100.001)')
 assert page.evaluate('project.slides.length')==12
 assert not errors,errors
 print('PASS: 8 templates, search, 7 new shapes, native PPTX geometry, JSON, undo/redo, all templates within canvas');b.close()
