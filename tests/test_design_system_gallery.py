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
    p.click('#createStyleDetails > summary')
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
    palettes=p.evaluate("""()=>{
      const list=themes.filter(t=>String(t.family).startsWith('system-')&&t.id!==t.family);
      return list.map(t=>{
        const theme=validTheme(t);
        const source={...blank(),layout:'title',heading:'Идеи и решения',body:'От анализа к выводам',theme};
        const cover=systemComposition(source,theme,0);
        const body={...blank(),heading:'Ключевые направления',body:'Первый тезис\\nВторой тезис',theme};
        const content=systemComposition(body,theme,1);
        return {id:t.id,family:t.family,text:contrast(t.bg,t.fg),accent:contrast(t.bg,t.ac),
          native:!!cover&&!!content&&isSafeVisualTransformation(source,cover)&&isSafeVisualTransformation(body,content)};
      });
    }""")
    assert len(palettes)>=10 and len({t['id'] for t in palettes})==len(palettes)
    assert len({t['family'] for t in palettes})==5
    assert all(t['text']>=4.5 and t['accent']>=4.5 and t['native'] for t in palettes),palettes
    for t in palettes:
        p.select_option('#quickStyle',t['id'])
        assert p.input_value('#genTheme')==t['id']
        assert p.evaluate('generatedTheme().id')==t['id']
        assert p.evaluate('generatedTheme().family')==t['family']
        assert p.locator('#systemLivePreview .slide.free').count()==2
    assert p.evaluate('JSON.stringify(project)')==before
    p.set_viewport_size({'width':390,'height':850})
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
    # Mobile navigation reveals closed work areas without mutating the deck.
    p.evaluate("""()=>{
      document.getElementById('cancelgen').click();
      document.querySelector('.workspace').classList.add('studio-mode','props-closed','tools-closed');
      window.beforeNavigation=JSON.stringify(project);
    }""")
    assert p.locator('#mobileProps').is_visible()
    p.click('#mobileProps')
    assert p.locator('.right').is_visible()
    assert p.locator('#focusStudio').get_attribute('aria-pressed')=='false'
    p.click('#mobileBackProps')
    p.click('#mobileDesign')
    assert p.locator('.toolpanel').is_visible()
    assert p.locator('#designPane').is_visible()
    p.click('#mobileBackTools')
    p.click('#mobileSlides')
    assert p.locator('.left').is_visible()
    p.click('#mobileBackSlides')
    assert p.evaluate('JSON.stringify(project)===beforeNavigation')
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
    p.set_viewport_size({'width':1440,'height':1000})
    assert p.locator('#mobileCanvas').is_hidden()
    assert p.locator('#mobileBackProps').is_hidden()
    browser.close()
    print('PASS: visual selection, real slide previews, theme synchronization and no project mutation')
