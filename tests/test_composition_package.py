from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.evaluate("""() => {
      project=validate({theme:themes[0],slides:[{...blank(),layout:'title',heading:'Тема'},{...blank(),heading:'Природная среда',body:'Леса и реки\\nЖивотные и растения',source:'Учебный материал',notes:'Доклад'}]});
      selected=1;changed();window.originalComposition=JSON.stringify(project);
      document.getElementById('compositionOpen').click();
    }""")
    assert page.locator('#compositionChoices button[data-composition-index]').count()>=2
    page.locator('#compositionChoices button[data-composition-index]').first.click()
    assert page.evaluate('JSON.stringify(project)===originalComposition')
    page.click('#compositionApply')
    assert page.evaluate("""() => {
      const before=JSON.parse(originalComposition),s=slide();
      return s.layout==='free' && ['heading','body','notes','source'].every(k=>s[k]===before.slides[1][k]) && JSON.stringify(project.slides[0])===JSON.stringify(before.slides[0]);
    }""")
    page.evaluate("document.getElementById('undo').click()")
    assert page.evaluate('JSON.stringify(project)===originalComposition')
    assert page.evaluate("""() => {
      const s={...slide(),layout:'free',elements:[{kind:'text',text:'Новый ручной текст'}]};
      return slideCompositionOptions(s,1,project.theme).length===0;
    }""")
    browser.close()
    print('PASS: composition options, selective apply, undo and stale text protection')
