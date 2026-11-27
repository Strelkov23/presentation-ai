from pathlib import Path
from playwright.sync_api import sync_playwright
p=Path(__file__).resolve().parents[1];s=(p/'index.html').read_text()
for f in ['vendor/pptxgen.bundle.js','app.js','free.js','library.js','ai.js','documents.js','design.js','visuals.js','datacharts.js','knowledge.js','photos.js','presenter.js']:
 s=s.replace(f'<script src="{f}"></script>', '<script>'+ (p/f).read_text().replace('</script','<\\/script')+'</script>')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.on('dialog',lambda d:d.accept());page.set_content(s);page.wait_for_timeout(200)
 assert page.locator('#thumbs .mini .slide').count()==4
 page.screenshot(path='/tmp/studio06.png')
 page.locator('#stage h1').dblclick();page.keyboard.insert_text('Новый заголовок');page.keyboard.press('Enter');assert page.evaluate('slide().heading')=='Новый заголовок'
 page.locator('[data-tool=elements]').click();assert page.locator('#elementPane').is_visible();page.locator('#elementPane [data-add=rect]').click();assert page.evaluate('slide().layout')=='free';assert page.evaluate('slide().elements.length')==3
 grip=page.locator('#stage .resizeGrip');box=grip.bounding_box();old=page.evaluate('slide().elements[2].w');page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2);page.mouse.down();page.mouse.move(box['x']+45,box['y']+20,steps=6);page.mouse.up();assert page.evaluate('slide().elements[2].w')>old
 page.locator('#elementPane [data-add=text]').click();node=page.locator('#stage .freeobj.text').last;node.dblclick();page.keyboard.insert_text('Текст прямо на слайде');page.keyboard.press('Control+Enter');assert page.evaluate('slide().elements[3].text')=='Текст прямо на слайде'
 page.locator('#zoom').fill('140');assert page.locator('#zoomLabel').inner_text()=='140%';page.click('#fitZoom');assert page.locator('#zoomLabel').inner_text()=='100%'
 page.click('#closeTools');assert not page.locator('#toolpanel').is_visible();page.locator('[data-tool=design]').click();assert page.locator('#designPane').is_visible();page.click('#closeProps');assert not page.locator('.right').is_visible();page.click('#toggleProps');assert page.locator('.right').is_visible()
 page.locator('[data-tool=ai]').click();assert page.locator('#gen').is_visible();page.click('#cancelgen');page.locator('[data-tool=projects]').click();assert page.locator('#libraryDialog').is_visible();page.click('#closeLibrary');page.set_viewport_size({'width':390,'height':850});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+2');assert not errors,errors
 print('PASS: real thumbnails, inline title/free text, resize handle, zoom, panels, AI and projects, mobile width');b.close()
