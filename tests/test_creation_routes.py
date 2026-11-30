"""Creation routes: visible choice, honest capability hints and preserved project."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    p.on('pageerror',lambda error:errors.append(str(error)))
    p.set_content(editor_html())
    p.evaluate('simplifyPublicStudio()')
    p.click('#generate')
    before=p.evaluate('JSON.stringify(project)')
    assert p.locator('#topic').is_visible() and p.locator('#material').is_visible()
    assert p.locator('#count').is_visible() and p.locator('#docfiles').is_visible()
    assert p.locator('#makeai').is_visible()
    assert all(p.locator('#'+id).is_hidden() for id in ('createRoute','genTask','audience','genGenre','genTerms','quickStyle','systemLivePreview'))
    p.click('#createStyleDetails > summary')
    assert p.locator('#quickStyle').is_visible()
    p.click('#createStyleDetails > summary')
    p.click('#createAdvanced > summary')
    assert p.locator('#createRoute').is_visible()
    assert p.locator('[data-create-route=browser]').is_visible()
    assert p.locator('[data-create-route=browser]').get_attribute('aria-pressed')=='true'
    assert 'загрузк' in p.locator('#createRouteHint').inner_text()
    p.fill('#topic','История науки')
    p.click('[data-create-route=summary]')
    assert p.input_value('#genmode')=='summary'
    assert p.locator('[data-create-route=summary]').get_attribute('aria-pressed')=='true'
    assert p.locator('#make').is_visible()
    assert p.locator('#makeai').is_hidden()
    assert p.locator('#createSources').get_attribute('open') is not None
    assert 'план для заполнения' in p.locator('#createRouteHint').inner_text()
    p.click('[data-create-route=browser]')
    assert p.input_value('#genmode')=='browser'
    assert p.locator('#makeai').is_visible()
    assert p.locator('#make').is_hidden()
    assert p.input_value('#topic')=='История науки'
    assert p.evaluate('JSON.stringify(project)')==before
    p.evaluate("document.getElementById('makeai').disabled=true")
    assert p.locator('[data-create-route=summary]').is_disabled()
    p.evaluate("document.getElementById('makeai').disabled=false")
    assert p.locator('[data-create-route=summary]').is_enabled()
    p.set_viewport_size({'width':390,'height':850})
    assert p.locator('#createRoute').is_visible()
    assert p.evaluate("""()=>{
      const b=document.getElementById('createRoute').getBoundingClientRect();
      return b.left>=0&&b.right<=innerWidth+1;
    }""")
    p.click('#cancelgen')
    assert p.evaluate('JSON.stringify(project)')==before
    assert not errors,errors
    browser.close()
    print('PASS: creation routes, mode synchronization, busy guard, mobile width and project preservation')
