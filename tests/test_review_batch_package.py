from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.evaluate("""() => {
      project=validate({theme:themes[0],slides:[
        {...blank(),layout:'title',heading:'Обзор'},
        {...blank(),layout:'chart',heading:'Ошибочная диаграмма',body:'А | 2\\nБ | неизвестно',source:'Исходные данные'},
        {...blank(),layout:'chart',heading:'Другая диаграмма',body:'В | 3\\nГ | неизвестно',source:'Исходные данные'},
        {...blank(),layout:'free',heading:'Ручной слайд',elements:validElements([{kind:'text',text:'Ручное оформление',x:10,y:15,w:80,h:20,font:24,color:'#111111',locked:true}])}
      ]});
      selected=1;changed();window.reviewBatchBefore=JSON.stringify(project);
      document.getElementById('deckReviewOpen').click();
    }""")
    page.select_option('#deckReviewCategory','structure')
    assert page.locator('#deckReviewGrid [data-review-index="1"]').count()==1
    page.check('#deckReviewGrid [data-review-select="1"]')
    page.fill('#deckReviewSearch','Другая диаграмма')
    assert 'Выбрано 1' in page.locator('#deckReviewSelectionStatus').inner_text()
    page.click('#deckReviewSelectFiltered')
    assert 'Выбрано 2' in page.locator('#deckReviewSelectionStatus').inner_text()
    page.click('#deckReviewRepairSelected')
    assert page.locator('#repairDialog').is_visible()
    assert page.evaluate('JSON.stringify(project)===reviewBatchBefore')
    assert page.locator('#repairList input[data-index="1"]').count()==1
    assert page.locator('#repairList input[data-index="2"]').count()==1
    page.click('#repairSelectNone')
    assert page.locator('#repairApply').is_disabled()
    page.check('#repairList input[data-index="1"]')
    page.click('#repairApply')
    assert page.evaluate("""() => {
      const old=JSON.parse(reviewBatchBefore);
      return project.slides[1].layout==='body' &&
        project.slides[1].body===old.slides[1].body &&
        project.slides[1].source===old.slides[1].source &&
        JSON.stringify(project.slides[2])===JSON.stringify(old.slides[2]) &&
        JSON.stringify(project.slides[3])===JSON.stringify(old.slides[3]);
    }""")
    browser.close()
    print('PASS: categorized review, cross-filter selection, selective repair and protected content')
