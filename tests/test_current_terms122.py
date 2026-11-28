from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    r=p.evaluate("""()=>{const s={...blank(),heading:'Конечный спрос',body:'Выпуск',notes:'Инвестиции',source:'Скрытый источник',layout:'free',elements:[{kind:'text',text:'Учёт'},{kind:'text',text:'Выпуск',hidden:true},{kind:'text',text:'Скрытый источник'},{kind:'text',text:'Невидимый',opacity:0},{kind:'text',text:'C++'}]};return currentTermCoverage({slides:[{...blank(),layout:'title',heading:'Выпуск'},s,{...blank(),heading:'Конечный',body:'спрос'}]},['учет','Выпуск','Конечный спрос','Инвестиции','Скрытый источник','Невидимый','C++'])}""")
    assert [m['status'] for m in r['matches']]==['visible','absent','absent','notes_only','absent','absent','visible'],r
    assert r['matches'][0]['slides']==[2]
    b.close()
    print('PASS: current project required concept coverage, hidden text and source exclusion')
