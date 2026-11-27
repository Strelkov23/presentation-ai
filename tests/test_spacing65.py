"""Regression: edge-to-edge spacing, canvas centering and group protection."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import re
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1440,'height':1000})
    errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(html)
    page.select_option('#layout','free')
    page.evaluate("""()=>{slide().elements=validElements([{kind:'rect',x:10,y:10,w:10,h:10},{kind:'rect',x:30,y:30,w:20,h:10},{kind:'rect',x:75,y:75,w:15,h:15}]);changed()}""")
    page.click('#selectAllObjects')
    page.locator('[data-align=gapX]').click()
    assert page.evaluate('slide().elements.map(o=>o.x)')==[10,37.5,75]
    page.locator('[data-align=gapY]').click()
    assert page.evaluate('slide().elements.map(o=>o.y)')==[10,42.5,75]
    page.click('#undo')
    assert page.evaluate('slide().elements.map(o=>o.y)')==[10,30,75]
    page.select_option('#elementSelect','0')
    page.locator('[data-align=canvasX]').click()
    assert page.evaluate('slide().elements[0].x')==45
    page.locator('[data-align=canvasY]').click()
    assert page.evaluate('slide().elements[0].y')==45
    page.evaluate("""()=>{slide().elements[0].group='a';slide().elements[1].group='a';slide().elements[2].locked=true;changed()}""")
    page.locator('#stage').focus()
    page.keyboard.press('Control+a')
    assert page.evaluate('studioLayerSelection()')==[0,1]
    assert page.locator('[data-align=gapX]').is_disabled()
    before=page.evaluate('slide().elements[1].x-slide().elements[0].x')
    page.locator('[data-align=canvasX]').click()
    assert abs(page.evaluate('slide().elements[1].x-slide().elements[0].x')-before)<.02
    assert page.evaluate('slide().elements[2].x')==75
    assert not errors,errors
    b.close()
    print('PASS: equal gaps, centering, undo, groups, locked-object exclusion')
