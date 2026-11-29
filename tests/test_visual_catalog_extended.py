"""Browser and native PowerPoint: expanded visual catalog, filters, cached previews."""
from playwright.sync_api import sync_playwright
from pptx import Presentation
from browser_harness import editor_html
import base64, io
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.click('[data-tool=elements]')
    assert page.locator('[data-visual]').count()==16
    page.select_option('#visualCategory','research')
    assert set(page.locator('[data-visual]').evaluate_all('nodes=>nodes.map(n=>n.dataset.visual)'))=={'cycle','evidence','method','findings'}
    page.fill('#visualSearch','наука исследование')
    assert page.locator('[data-visual]').count()>=2
    page.fill('#visualSearch','')
    page.select_option('#visualCategory','all')
    page.evaluate("window.cachedPreview=document.querySelector('[data-visual=roadmap]');refresh()")
    assert page.evaluate("cachedPreview===document.querySelector('[data-visual=roadmap]')")
    ids=['roadmap','evidence','method','risk','lesson','glossary','balance','findings']
    for ident in ids:
        page.locator(f'[data-visual={ident}]').evaluate('b=>b.click()')
        assert page.evaluate("""()=>slide().layout==='free'&&slide().elements.length<=40&&slide().elements.every(o=>o.x>=0&&o.y>=0&&o.x+o.w<=100.001&&o.y+o.h<=100.001)"""),ident
    assert page.evaluate('project.slides.length')==12
    raw=base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'))
    ppt=Presentation(io.BytesIO(raw))
    assert len(ppt.slides)==12
    for exported in list(ppt.slides)[1:9]:
        assert sum(bool(getattr(sh,'text','').strip()) for sh in exported.shapes)>=5
    browser.close()
    print('PASS: sixteen catalog templates, categories, keyword search, cached preview, native PPTX')
