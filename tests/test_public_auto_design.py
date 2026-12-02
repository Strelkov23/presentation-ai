"""Public auto-design selects real composition families and previews both layouts."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    p.evaluate('simplifyPublicStudio()')
    p.click('#generate')
    before=p.evaluate('JSON.stringify(project)')
    assert p.input_value('#genTheme')=='auto-topic'
    p.click('#createStyleDetails > summary')
    for title,expected in [('История литературы','system-journal'),('Цифровые технологии','system-studio'),('Экономика предприятия','system-brief'),('Природа леса','system-atlas'),('Научное исследование','system-academic')]:
        p.fill('#topic',title)
        assert p.evaluate('generatedTheme().family')==expected
        assert p.evaluate('generatedTheme().id')==p.evaluate('publicThemeChoices(resolveTopic(),document.getElementById("genGenre").value)[0].id')
        assert p.locator('#systemLivePreview .slide').count()==2
        assert p.locator('#systemLivePreview .slide.free').count()==2
    p.select_option('#quickStyle','science')
    assert p.evaluate('generatedTheme().id')=='science'
    assert p.locator('#systemLivePreview').is_hidden()
    assert p.locator('#genThemePreview').is_visible()
    p.select_option('#quickStyle','auto-topic')
    assert p.locator('#systemLivePreview').is_visible()
    assert p.evaluate('JSON.stringify(project)')==before
    p.set_viewport_size({'width':390,'height':850})
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
    browser.close()
    print('PASS: automatic composition system selection, live previews and manual override')
