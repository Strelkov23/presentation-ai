"""Catalog pagination, search, stable selection and protected source content."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    count=page.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),heading:'Природная среда',body:'Леса и реки\\nКлимат и почва',source:'Учебный материал',notes:'Доклад'}]});
      selected=0;changed();window.before=JSON.stringify(project);
      const opts=slideCompositionOptions(slide(),0,themeOf(slide()),{catalog:true});
      document.getElementById('compositionOpen').click();
      return opts.length;
    }""")
    assert count>6,count
    assert page.locator('#compositionChoices button[data-composition-index]').count()==6
    first=page.locator('#compositionChoices button[data-composition-index]').first
    first.click()
    assert page.locator('#compositionApply').is_enabled()
    page.click('#compositionNext')
    assert page.locator('#compositionPage').inner_text().startswith('2 /')
    assert page.locator('#compositionApply').is_enabled()
    page.click('#compositionPrev')
    assert first.get_attribute('aria-pressed')=='true'
    page.select_option('#compositionCategory','geometry')
    assert not page.locator('#compositionApply').is_enabled()
    page.fill('#compositionSearch','боковой заголовок')
    assert page.locator('#compositionChoices button[data-composition-index]').count()==1
    page.fill('#compositionSearch','несуществующий макет')
    assert page.locator('#compositionChoices button[data-composition-index]').count()==0
    assert page.locator('#compositionApply').is_disabled()
    page.fill('#compositionSearch','боковой заголовок')
    page.locator('#compositionChoices button[data-composition-index]').first.click()
    assert page.evaluate('JSON.stringify(project)===before')
    page.click('#compositionApply')
    assert page.evaluate("""()=>{
      const old=JSON.parse(before).slides[0],s=slide();
      return s.layout==='free'&&['heading','body','notes','source'].every(k=>s[k]===old[k]);
    }""")
    page.click('#undo')
    assert page.evaluate('JSON.stringify(project)===before')
    browser.close()
    print('PASS: full catalog, bounded previews, search, category, selection and undo')
