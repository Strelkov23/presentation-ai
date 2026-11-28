from pathlib import Path
import re, json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
    p.set_content(html)
    before=p.evaluate('JSON.stringify(project)')
    p.evaluate("""()=>{const deck=validate({theme:themes[0],slides:[{...blank(),layout:'title',heading:'Доклад'},{...blank(),heading:'Слайд 2',body:'Тезис',source:'Документ А',notes:'Проверить предпосылки'}]});window.proofExpected=presentationQualityReport(deck);window.proofPromise=previewGeneratedDeck(deck,'Проверка')}""")
    assert p.locator('#generatedProof').is_visible()
    assert p.locator('#generatedProofGrid [data-proof-index]').count()==2
    evidence=p.locator('[data-proof-index="1"] details').filter(has=p.locator('summary',has_text='Текст, источник, заметки'))
    evidence.locator('summary').click()
    assert 'Документ А' in evidence.inner_text()
    assert 'Проверить предпосылки' in evidence.inner_text()
    p.check('#generatedProofFlagged')
    assert p.locator('#generatedProofGrid [data-proof-index]').count()==p.evaluate('proofExpected.flagged')
    with p.expect_download() as dl:
        p.click('#generatedProofReport')
    report=json.loads(dl.value.path().read_text(encoding='utf-8'))
    assert report==p.evaluate('proofExpected')
    p.click('#generatedProofCancel')
    assert p.evaluate('async()=>await proofPromise') is None
    assert p.locator('#generatedProof').count()==0
    assert p.evaluate('JSON.stringify(project)')==before
    b.close()
    print('PASS: generation proof warnings, filter, source details, report export, non-destructive cancel')
