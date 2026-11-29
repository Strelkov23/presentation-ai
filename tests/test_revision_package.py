from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.evaluate("""() => {
      project=validate({theme:themes[0],slides:[{...blank(),heading:'Тема',body:'Первый текст',source:'Источник',notes:'Заметки'}]});
      selected=0;changed();window.originalRevision=JSON.stringify(project);
      document.getElementById('reviseTextOpen').click();
    }""")
    page.fill('#reviseNew','Уточнённый текст')
    page.click('#revisePreview')
    assert page.locator('#revisePreviews .slide').count()==2
    assert page.evaluate('JSON.stringify(project)===originalRevision')
    page.click('#reviseApply')
    assert page.evaluate("slide().body==='Уточнённый текст' && slide().source==='Источник' && slide().notes==='Заметки'")
    page.evaluate("document.getElementById('undo').click()")
    assert page.evaluate('JSON.stringify(project)===originalRevision')
    integrity=page.evaluate(r"""()=>{
      const diff=presentationRevisionIntegrity('Рост +8%, выпуск 12,5 млн ₽, +8%. «Точная цитата»','Рост +8%, выпуск 13,5 млн ₽. «Изменённая цитата»');
      const same=presentationRevisionIntegrity('Выпуск 12,5 млн ₽. «Цитата»','«Цитата». Выпуск 12,5 млн ₽.');
      return {diff,same};
    }""")
    assert set(integrity['diff']['removed'])=={'+8%','12,5 млн ₽'},integrity
    assert integrity['diff']['added']==['13,5 млн ₽'],integrity
    assert integrity['diff']['removedQuotes']==['«Точная цитата»']
    assert integrity['diff']['addedQuotes']==['«Изменённая цитата»']
    assert not any(integrity['same'].values())
    page.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),heading:'Показатели',body:'Рост +8%.',source:'Источник'}]});
      selected=0;changed();window.beforeIntegrity=JSON.stringify(project);
      document.getElementById('reviseTextOpen').click();
    }""")
    page.fill('#reviseNew','Рост +9%.')
    page.click('#revisePreview')
    assert '+8%' in page.locator('#revisePreviews .warn').inner_text()
    assert '+9%' in page.locator('#revisePreviews .warn').inner_text()
    page.once('dialog',lambda d:d.dismiss())
    page.click('#reviseApply')
    assert page.evaluate('JSON.stringify(project)===beforeIntegrity')
    page.once('dialog',lambda d:d.accept())
    page.click('#reviseApply')
    assert page.evaluate("slide().body==='Рост +9%.'")
    batch=page.evaluate("""()=>{
      const deck={slides:[{...blank(),heading:'Рост',body:'Рост +8%.'}]};
      return presentationBatchCandidates(deck,presentationBatchTargets(deck,[0],'body'),'body',[{id:1,text:'Рост +9%.'}])[0].integrity;
    }""")
    assert len(batch)==2 and '+8%' in batch[0] and '+9%' in batch[1],batch
    browser.close()
    print('PASS: targeted revision preview, apply and undo')
