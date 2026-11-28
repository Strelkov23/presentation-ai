from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.on('dialog',lambda dialog:dialog.accept())
    page.set_content(editor_html())
    page.evaluate("""() => {
      window.proofBefore=JSON.stringify(project);
      window.proofDeck=validate({theme:themes[0],slides:[
        {...blank(),layout:'title',heading:'Обложка'},
        {...blank(),heading:'Первый тезис',body:'Исходный текст',source:'Учебный материал',notes:'Доклад'},
        {...blank(),heading:'Второй тезис',body:'Другой текст'}
      ]});
      window.proofPending=previewGeneratedDeck(proofDeck,'Тест');
    }""")
    page.get_by_role('button',name='Переместить ниже слайд 2',exact=True).click()
    assert 'Второй тезис' in page.locator('#generatedProofGrid [data-proof-index="1"] strong').inner_text()
    page.click('#generatedProofUndo')
    card=page.locator('#generatedProofGrid [data-proof-index="1"]')
    card.get_by_text('Уточнить текст',exact=True).click()
    card.get_by_label('Текстовое поле слайда 2').select_option('1')
    card.get_by_label('Новый текст слайда 2').fill('Новый текст')
    card.get_by_role('button',name='Сохранить текст в черновике').click()
    page.get_by_role('button',name='Исключить слайд 3',exact=True).click()
    assert page.locator('#generatedProofGrid [data-proof-index]').count()==2
    assert page.evaluate('JSON.stringify(project)===proofBefore')
    assert page.evaluate("proofDeck.slides[1].body==='Исходный текст' && proofDeck.slides.length===3")
    page.click('#generatedProofApply')
    result=page.evaluate('async()=>await proofPending')
    assert len(result['slides'])==2
    assert result['slides'][1]['body']=='Новый текст'
    assert result['slides'][1]['source']=='Учебный материал' and result['slides'][1]['notes']=='Доклад'
    assert page.evaluate('JSON.stringify(project)===proofBefore')
    # After 26 effective edits, undo restores only the last 25. Reset still
    # has to reach the original state without changing the existing project.
    page.evaluate("()=>{window.proofPending=previewGeneratedDeck(proofDeck,'Проверка длинной истории')}")
    for i in range(26):
        card=page.locator('#generatedProofGrid [data-proof-index="1"]')
        card.get_by_text('Уточнить текст',exact=True).click()
        card.get_by_label('Текстовое поле слайда 2').select_option('1')
        card.get_by_label('Новый текст слайда 2').fill(f'Правка {i}')
        card.get_by_role('button',name='Сохранить текст в черновике').click()
    for _ in range(25):
        page.click('#generatedProofUndo')
    assert page.locator('#generatedProofUndo').is_disabled()
    assert page.locator('#generatedProofReset').is_enabled()
    page.click('#generatedProofReset')
    assert page.locator('#generatedProofReset').is_disabled()
    page.click('#generatedProofApply')
    restored=page.evaluate('async()=>await proofPending')
    assert restored['slides'][1]['body']=='Исходный текст'
    assert page.evaluate('JSON.stringify(project)===proofBefore')
    browser.close()
    print('PASS: editable proof isolation, reorder, undo, text edit, removal and confirmed draft')
