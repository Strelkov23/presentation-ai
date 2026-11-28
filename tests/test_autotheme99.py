from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    p.click('#generate')
    p.select_option('#genTheme','auto-topic')
    for topic,expected in [('Животные и растения леса','forest'),('История древнего мира','history'),('Выставка живописи','editorial'),('Компьютерные технологии','tech'),('Бюджет предприятия','business')]:
        p.fill('#topic',topic)
        assert p.evaluate('generatedTheme().id')==expected
        assert 'Рекомендованная палитра' in p.locator('#genThemeReason').inner_text()
    p.select_option('#genmode','ai')
    p.fill('#topic','Моя идея')
    p.select_option('#genGenre','creative')
    assert p.evaluate('generatedTheme().id')=='editorial'
    p.select_option('#genTheme','science')
    assert p.evaluate('generatedTheme().id')=='science'
    assert not p.locator('#genThemeReason').inner_text()
    b.close()
    print('PASS: offline topic recommendations, genre fallback, manual override')
