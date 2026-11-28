from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
    p.set_content(html)
    p.evaluate("""()=>{project=validate({theme:themes[0],slides:[{...blank(),heading:'Первый'},{...blank(),heading:'Второй',body:'Один\\nДва',reveal:true},{...blank(),heading:'Третий'}]});selected=0;changed()}""")
    before=p.evaluate('JSON.stringify(project)')
    p.click('#present')
    p.select_option('#showJump','2')
    assert p.evaluate('shown')==2
    p.select_option('#showJump','1')
    assert p.locator('#showstage .bullet.unrevealed').count()==2
    p.click('#nextshow')
    assert p.locator('#showstage .bullet.unrevealed').count()==1
    p.select_option('#showJump','0')
    p.click('#showAuto')
    p.select_option('#showJump','2')
    assert p.locator('#showAuto').get_attribute('aria-pressed')=='false'
    p.click('#exitshow')
    assert p.evaluate('JSON.stringify(project)')==before
    with p.expect_download() as dl:
        p.locator('#downloadShow').evaluate('e=>e.click()')
    exported=dl.value.path().read_text(encoding='utf-8')
    p.set_content(exported)
    p.select_option('#jump','1')
    assert p.locator('#showstage > article:not([hidden]) h1').inner_text()=='Второй'
    assert p.locator('#showstage > article:not([hidden]) .unrevealed').count()==2
    p.click('#forward')
    assert p.locator('#showstage > article:not([hidden]) .unrevealed').count()==1
    b.close()
    print('PASS: direct navigation, reveal reset, autoplay pause, standalone HTML')
