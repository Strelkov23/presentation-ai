from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    p.evaluate("""()=>{project=validate({theme:themes[0],slides:[{...blank(),heading:'Введение'},{...blank(),heading:'Экономика',notes:'Объём выпуска',source:'Отчёт'},{...blank(),layout:'free',heading:'Данные',elements:[{kind:'text',text:'Межотраслевой баланс',x:10,y:10,w:70,h:20}]}]});selected=0;changed()}""")
    p.fill('#slideSearch','отчет объем')
    assert p.locator('#thumbs .thumb:visible').count()==1
    assert p.locator('#thumbs .thumb:visible').get_attribute('data-slide-index')=='1'
    p.locator('#thumbs .thumb:visible').click()
    assert p.evaluate('selected')==1
    p.fill('#slideSearch','баланс')
    assert p.locator('#thumbs .thumb:visible').count()==1
    p.locator('#thumbs .thumb:visible').click()
    assert p.evaluate('selected')==2
    p.fill('#slideSearch','невозможное совпадение')
    assert p.locator('#slideSearchEmpty').is_visible()
    p.click('#clearSlideSearch')
    assert p.locator('#thumbs .thumb:visible').count()==3
    assert p.evaluate('selected')==2
    b.close()
    print('PASS: slide search, notes and source search, free-text search, correct navigation')
