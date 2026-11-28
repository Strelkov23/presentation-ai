from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    p.evaluate("""()=>{project=validate({theme:themes[0],slides:[{...blank(),heading:'Первый'},{...blank(),heading:'Второй'},{...blank(),heading:'Третий'}]});selected=0;changed();window.before=JSON.stringify(project)}""")
    p.evaluate('selected=1;refresh()')
    p.evaluate('slide().heading="Изменённый";changed()')
    p.click('#undo')
    assert p.evaluate('selected===1&&slide().heading==="Второй"&&JSON.stringify(project)===window.before')
    p.click('#redo')
    assert p.evaluate('selected===1&&slide().heading==="Изменённый"')
    p.evaluate('selected=2;refresh()')
    p.click('#add')
    assert p.evaluate('selected===3&&project.slides.length===4')
    p.click('#undo')
    assert p.evaluate('selected===2&&project.slides.length===3&&slide().heading==="Третий"')
    p.click('#redo')
    assert p.evaluate('selected===3&&project.slides.length===4')
    b.close()
    print('PASS: navigation-aware undo/redo for editing and adding slides')
