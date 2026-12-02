"""Verify the explicit source option never sends document content and opens a sourced deck."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    p.evaluate('simplifyPublicStudio()')
    p.on('dialog',lambda dialog:dialog.accept())
    p.click('#generate')
    p.fill('#topic','Госплан')
    p.select_option('#count','5')
    if p.locator('#createSources').get_attribute('open') is None:
        p.locator('#createSources > summary').click()
    p.fill('#material','Личный текст, который нельзя отправлять в сеть')
    p.click('#createPublicSources > summary')
    p.uncheck('#sourceArticleImage')
    p.evaluate("""()=>{
      window.searchQueries=[];
      PresentationOpenSources.findArticle=async function(topic){
       searchQueries.push(topic);
       return {id:123,title:'Госплан',accessed:'2026-11-29',extract:[
        'Государственный орган участвовал в составлении планов хозяйственного развития. Его работа включала согласование различных отраслей.',
        '== История ==',
        'Планы разрабатывались на основании сведений о производстве и потребностях. Согласование зависело от полноты исходных данных.',
        '== Методы ==',
        'Планирование предполагало сопоставление имеющихся ресурсов с поставленными хозяйственными задачами.',
        '== Ограничения ==',
        'Неполная информация могла затруднять сопоставление результатов хозяйственной деятельности с планами.'
       ].join(String.fromCharCode(10))};
      };
      PresentationBrowserAI.generate=async()=>{throw Error('AI should not be called')};
    }""")
    p.click('#sourceDeckNow')
    p.wait_for_function("document.getElementById('gen').hidden")
    deck=p.evaluate('project')
    assert len(deck['slides'])==5
    assert deck['slides'][0]['heading']=='Госплан'
    assert all('curid=123' in s['source'] and 'CC BY-SA' in s['notes'] for s in deck['slides'])
    assert p.evaluate('searchQueries')==['Госплан']
    assert all('Личный текст' not in s['body'] for s in deck['slides'])
    browser.close()
    print('PASS: source fallback without AI or document upload, attribution and deck commit')
