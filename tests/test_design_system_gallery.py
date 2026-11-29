"""Gallery uses actual editable compositions and changes only the generation theme."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    p.evaluate('simplifyPublicStudio()')
    p.click('#generate')
    before=p.evaluate('JSON.stringify(project)')
    p.locator('#createStyleGallery > summary').click()
    p.wait_for_function("document.querySelectorAll('#systemGallery .system-choice').length===5")
    assert p.locator('#systemGallery .slide').count()==10
    assert p.locator('#systemGallery .slide.free').count()==10
    p.locator('[data-system=system-journal]').click()
    assert p.input_value('#genTheme')=='system-journal'
    assert p.input_value('#quickStyle')=='system-journal'
    assert p.locator('[data-system=system-journal]').get_attribute('aria-pressed')=='true'
    assert p.evaluate('JSON.stringify(project)')==before
    p.select_option('#quickStyle','system-studio')
    assert p.locator('[data-system=system-studio]').get_attribute('aria-pressed')=='true'
    p.set_viewport_size({'width':390,'height':850})
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
    browser.close()
    print('PASS: visual selection, real slide previews, theme synchronization and no project mutation')
