from pathlib import Path
import re
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
html = re.sub(r'<script src="([^"]+)"></script>', lambda m: '<script>' + (ROOT / m[1]).read_text().replace('</script', '<\\/script') + '</script>', (ROOT / 'index.html').read_text())
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
    page.set_content(html)
    result = page.evaluate("""() => {
      const t=themes[0];
      const create=body=>({...blank(),layout:'body',heading:'Особенности природы',body,source:'Учебный материал',notes:'Исходные заметки'});
      const examples=[
        create('Среда: лес\\nПитание: насекомые'),
        create('Среда: лес\\nПитание: насекомые\\nОкрас: зелёный'),
        create('Среда: лес\\nПитание: насекомые\\nОкрас: зелёный\\nРазмер: небольшой')
      ];
      return examples.map(s=>{
        const original=JSON.stringify(s),next=autoVisualCandidate(s,t,true);
        if(!next)return {ok:false,reason:'No candidate'};
        const texts=next.elements.filter(e=>e.kind==='text').map(e=>e.text);
        const intact=lines(s.body).every(row=>{
          const i=row.indexOf(':');
          return texts.includes(row)||(texts.includes(row.slice(0,i+1))&&texts.includes(row.slice(i+1).trim()));
        });
        return {ok:next.layout==='free'&&intact&&next.body===s.body&&next.notes===s.notes&&next.source===s.source&&JSON.stringify(s)===original,texts};
      });
    }""")
    assert all(r['ok'] for r in result), result
    assert page.evaluate("""() => {
      const s={...blank(),layout:'body',heading:'Параметры',body:'Роль: первая\\nроль: вторая'};
      return autoVisualCandidate(s,themes[0],true)===null;
    }""")
    browser.close()
    print('PASS: topic-independent label layouts preserve content and reject duplicate labels')
