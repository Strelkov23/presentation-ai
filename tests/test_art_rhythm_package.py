from pathlib import Path
import re
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(html)
    result=page.evaluate("""() => {
      const s={...blank(),layout:'body',heading:'Природная среда',body:'Леса и реки\\nЖивотные и растения\\nКлимат и почва',source:'Учебный материал'};
      const before=JSON.stringify(s);
      return ['minimal','bold'].map(art=>{
        const t={...themes[0],art};
        const choices=editorialVariantOrder(s,art,new Map(),null,null,'varied');
        const options=choices.map(v=>editorialCandidate(s,t,v)).filter(v=>v&&isSafeVisualTransformation(s,v));
        return {art,count:options.length,unique:new Set(options.map(v=>JSON.stringify(v.elements))).size,intact:options.every(v=>v.body===s.body&&v.source===s.source),unchanged:before===JSON.stringify(s)};
      });
    }""")
    assert all(r['count']>=2 and r['count']==r['unique'] and r['intact'] and r['unchanged'] for r in result),result
    assert page.evaluate("""() => !editorialVariantOrder({heading:'Этапы работы',body:'1. Первый\\n2. Второй'},'editorial').includes(3)""")
    browser.close()
    print('PASS: diverse minimal and bold compositions with numbering safeguards')
