"""Editor panel state, keyboard navigation and mobile focus."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':900})
    errors=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.set_content(editor_html())
    p.evaluate('simplifyPublicStudio()')
    design=p.locator('[data-tool="design"]')
    elements=p.locator('[data-tool="elements"]')
    design.focus()
    p.keyboard.press('ArrowDown')
    assert elements.evaluate('(el)=>document.activeElement===el')
    p.keyboard.press('End')
    assert p.locator('[data-tool="projects"]').evaluate('(el)=>document.activeElement===el')
    p.keyboard.press('Home')
    assert design.evaluate('(el)=>document.activeElement===el')
    p.keyboard.press('ArrowRight')
    p.keyboard.press('Enter')
    assert elements.get_attribute('aria-expanded')=='true'
    p.click('#closeTools')
    assert elements.get_attribute('aria-expanded')=='false'
    assert elements.evaluate('(el)=>document.activeElement===el')
    design.click()
    p.click('#focusStudio')
    assert design.get_attribute('aria-expanded')=='false'
    p.click('#toggleProps')
    assert p.locator('#editorProperties').is_visible()
    assert p.locator('#toggleProps').get_attribute('aria-expanded')=='true'
    assert p.locator('#focusStudio').get_attribute('aria-pressed')=='false'
    p.click('#closeProps')
    assert p.locator('#toggleProps').evaluate('(el)=>document.activeElement===el')
    p.set_viewport_size({'width':390,'height':850})
    assert p.locator('#mobileCanvas').get_attribute('aria-pressed')=='true'
    assert p.locator('#editorSlides').is_hidden()
    p.click('#mobileSlides')
    assert p.locator('#editorCanvas').is_hidden()
    assert p.locator('#mobileSlides').get_attribute('aria-pressed')=='true'
    assert p.locator('#editorSlides').evaluate('(el)=>document.activeElement===el')
    p.click('#mobileBackSlides')
    assert p.locator('#editorCanvas').evaluate('(el)=>document.activeElement===el')
    p.click('#mobileProps')
    assert p.locator('#editorProperties').evaluate('(el)=>document.activeElement===el')
    assert p.locator('#editorCanvas').is_hidden()
    assert p.locator('#mobileProps').get_attribute('aria-pressed')=='true'
    p.click('#mobileDesign')
    assert p.locator('#toolpanel').is_visible()
    assert p.locator('#editorProperties').is_hidden()
    p.click('#mobileBackTools')
    assert p.locator('#editorCanvas').is_visible()
    assert p.locator('#toolpanel').is_hidden()
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
    p.set_viewport_size({'width':1440,'height':900})
    assert p.locator('#editorSlides').is_visible()
    assert p.locator('#editorCanvas').is_visible()
    assert not errors,errors
    browser.close()
    print('PASS: keyboard navigation, panel state, focus restoration and mobile transitions')
