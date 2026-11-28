from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.on('dialog',lambda d:d.accept())
    p.set_content(html)
    p.evaluate("""()=>{project=validate({theme:themes[0],slides:['А','Б','Анализ','Г'].map(heading=>({...blank(),heading}))});selected=0;changed()}""")
    p.locator('#slideBatchPanel summary').click()
    p.fill('#slideSearch','а')
    p.click('#batchSelectVisible')
    assert 'Выбрано 2' in p.locator('#slideBatchCount').inner_text()
    p.click('#clearSlideSearch')
    p.click('#batchEnd')
    assert p.evaluate('project.slides.map(s=>s.heading)')==['Б','Г','А','Анализ']
    p.click('#batchDuplicate')
    assert p.evaluate('project.slides.map(s=>s.heading)')==['Б','Г','А','Анализ','А','Анализ']
    p.click('#batchDelete')
    assert p.evaluate('project.slides.map(s=>s.heading)')==['Б','Г','А','Анализ']
    p.click('#undo')
    assert p.evaluate('project.slides.length')==6
    p.click('#undo')
    assert p.evaluate('project.slides.length')==4
    p.click('#undo')
    assert p.evaluate('project.slides.map(s=>s.heading)')==['А','Б','Анализ','Г']
    p.click('#batchSelectVisible')
    assert p.locator('#batchDelete').is_disabled()
    b.close()
    print('PASS: filtered batch selection, stable order, duplicate, delete, undo, last-slide protection')
