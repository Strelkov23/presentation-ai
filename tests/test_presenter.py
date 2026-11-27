from pathlib import Path
from playwright.sync_api import sync_playwright
import re
p=Path(__file__).resolve().parents[1]
s=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+ (p/m[1]).read_text().replace('</script','<\\/script')+'</script>',(p/'index.html').read_text())
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.set_content(s)
 page.click('#motionOpen');page.select_option('#motionType','fade');page.fill('#motionDuration','2');page.check('#motionReveal');page.click('#motionAll')
 assert page.evaluate('project.slides.every(s=>s.transition==="fade"&&s.duration===2&&s.reveal)')
 assert page.evaluate('validate(JSON.parse(JSON.stringify(project))).slides.every(s=>s.transition==="fade"&&s.duration===2&&s.reveal)')
 assert page.evaluate('validate({slides:[{transition:"invalid",duration:900}]}).slides[0].transition')=='none'
 page.click('#undo');assert page.evaluate('!project.slides[0].transition');page.click('#redo')
 before=page.evaluate('JSON.stringify(project)');page.click('#present');assert page.locator('#showstage .motion-fade').count()==1
 assert page.locator('#showstage .slide').bounding_box()['width']>500
 page.keyboard.press('ArrowRight');assert page.evaluate('shown')==1
 assert page.locator('#showstage .bullet.unrevealed').count()==4
 page.keyboard.press('ArrowRight');assert page.locator('#showstage .bullet.unrevealed').count()==3
 page.keyboard.press('ArrowLeft');assert page.locator('#showstage .bullet.unrevealed').count()==4
 page.click('#showNotes');assert page.locator('#presentNotes').is_visible();assert 'Далее:' in page.locator('#presentNext').inner_text()
 page.click('#showAuto');assert page.locator('#showstage .bullet.unrevealed').count()==0
 page.wait_for_function('shown===2',timeout=4000);page.wait_for_function('shown===3',timeout=4000);assert page.locator('#showAuto').get_attribute('aria-pressed')=='false'
 page.keyboard.press('Home');assert page.evaluate('shown')==0;page.keyboard.press('End');assert page.evaluate('shown')==3
 page.keyboard.press('Escape');assert not page.locator('#show').is_visible();assert page.evaluate('JSON.stringify(project)')==before
 page.set_viewport_size({'width':390,'height':844});page.locator('#present').evaluate('n=>n.click()');assert page.locator('#showstage .slide').bounding_box()['width']>250;page.click('#exitshow')
 assert not errors,errors
 print('PASS: transition settings, validation, undo/redo, bullet reveal, notes, autoplay, keyboard, mobile viewport, non-destructive presentation');b.close()
