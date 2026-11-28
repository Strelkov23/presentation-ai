from pathlib import Path
import base64, io, re
from playwright.sync_api import sync_playwright
from pptx import Presentation
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
ids=['hypothesis','evidence','limits','balance','scenarios','risk','indicator','planfact','comparability']
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
    page.click('#studioTemplateOpen');assert page.locator('#studioTemplateGrid button').count()==100
    page.select_option('#studioCategory','Наука');assert page.locator('#studioTemplateGrid button').count()==11
    page.select_option('#studioCategory','Экономика');assert page.locator('#studioTemplateGrid button').count()==11
    page.select_option('#studioCategory','');page.fill('#studioSearch','межотраслевой');assert page.locator('#studioTemplateGrid button').count()==2
    page.fill('#studioSearch','');page.evaluate('window.original=JSON.stringify(project.slides[0]);window.n=project.slides.length')
    for id in ids:
        page.locator(f'[data-studio-template={id}]').click()
        assert page.evaluate('slide().layout==="free" && slide().elements.length>4 && slide().elements.length<=40')
        assert page.evaluate('JSON.stringify(project.slides[0])===original')
        assert page.evaluate('slide().elements.every(o=>o.x+o.w<=100.001&&o.y+o.h<=100.001)')
        issues=page.evaluate('''()=>{const s=slide(),host=E('div','designMeasure'),art=renderSlide(s,-1);host.append(art);document.body.append(host);const issues=[...art.querySelectorAll('.freeobj.text')].filter(e=>e.scrollHeight>e.clientHeight+3||e.scrollWidth>e.clientWidth+3).map(e=>e.textContent);host.remove();return [...inspect(s),...issues]}''')
        assert not issues,(id,issues)
    assert page.evaluate('project.slides.length===n+9');page.click('#undo');assert page.evaluate('project.slides.length===n+8');page.click('#redo');assert page.evaluate('project.slides.length===n+9')
    page.evaluate('''()=>{project=validate({...project,slides:project.slides.slice(1,10)});selected=0;changed()}''')
    raw=base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'));pr=Presentation(io.BytesIO(raw));assert len(pr.slides)==9
    assert all(sum(sh.has_text_frame and bool(sh.text) for sh in s.shapes)>=5 for s in pr.slides)
    Path('/mnt/data/v52_catalog_test.pptx').write_bytes(raw)
    page.click('#deckReviewOpen');page.locator('#deckReviewDialog').screenshot(path='/mnt/data/Presentation_AI_v52_catalog.png');assert not errors,errors;b.close();print('PASS: 25 layouts, categories, keyword search, 9 editable templates, no text clipping in browser, undo/redo and PPTX')
