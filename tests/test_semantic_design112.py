from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page()
    p.set_content(html)
    r=p.evaluate("""()=>{const order=(heading,body,usage=new Map(),last=null)=>editorialVariantOrder({...blank(),heading,body},'editorial',usage,last);return {short:order('Мысль','Короткий тезис'),long:order('Мысль','Длинный тезис '.repeat(14)),parallel:order('Свойства','Прочность\\nГибкость'),sequence:order('Этапы работы','Подготовка\\nПроверка'),diverse:order('Свойства','Прочность\\nГибкость',new Map([['editorial:multi:0',1]]),'editorial:multi:0')}}""")
    assert r['short'][0]==3 and r['long'][0]==4,r
    assert r['parallel'][0]==0 and 3 not in r['parallel'],r
    assert r['sequence'][0]==3 and r['diverse'][0]!=0,r
    b.close()
    print('PASS: semantic composition preference, no false ordering, diversity')
