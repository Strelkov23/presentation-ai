"""Thematic deck kits: selective insertion, undo and generation palette handoff."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    p.on('pageerror',lambda error:errors.append(str(error)))
    p.set_content(editor_html())
    p.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),heading:'Исходный слайд',body:'Данные 120 тонн',notes:'Заметки'}]});
      selected=0;changed();
      window.originalDeck=JSON.stringify(project);
      simplifyPublicStudio();
    }""")
    p.click('#studioTemplateOpen')
    assert p.locator('[data-deck-kit]').count()==6
    p.click('[data-deck-kit=academic]')
    assert p.locator('[data-kit-page]').count()==7
    p.click('#studioKitSelectNone')
    assert p.locator('#studioKitApply').is_disabled()
    p.check('[data-kit-page="1"]')
    p.check('[data-kit-page="3"]')
    assert '(2)' in p.locator('#studioKitApply').inner_text()
    p.click('#studioKitApply')
    assert p.evaluate("""()=>{
      const original=JSON.parse(originalDeck);
      return project.slides.length===3&&
        JSON.stringify(project.slides[0])===JSON.stringify(original.slides[0])&&
        project.slides[1].heading==='Исследовательский вопрос'&&
        project.slides[2].heading==='Аргумент и доказательство'&&
        project.slides.slice(1).every(s=>s.layout==='free'&&s.elements.length>0&&s.theme.id==='kit-academic');
    }""")
    p.click('#undo')
    assert p.evaluate('JSON.stringify(project)===originalDeck')
    p.click('#studioKitGenerate')
    assert p.input_value('#genTheme')=='kit-academic'
    assert p.input_value('#quickStyle')=='kit-academic'
    assert p.evaluate("""()=>{
      const k=kitTheme(deckKits[0]),t=generatedTheme();
      return ['bg','fg','ac','font'].every(key=>k[key]===t[key])&&JSON.stringify(project)===originalDeck;
    }""")
    p.click('#cancelgen')
    p.evaluate("""()=>{
      project=validate({theme:themes[0],slides:Array.from({length:99},()=>({...blank()}))});
      selected=0;changed();
    }""")
    p.click('#studioKitSelectAll')
    assert p.locator('#studioKitApply').is_disabled()
    p.click('#studioKitSelectNone')
    p.check('[data-kit-page="0"]')
    assert p.locator('#studioKitApply').is_enabled()
    p.click('#studioKitApply')
    assert p.evaluate('project.slides.length===100')
    assert p.locator('#studioKitApply').is_disabled()
    assert not errors,errors
    browser.close()
    print('PASS: selected kit pages, preserved source, undo, capacity and generation style')
