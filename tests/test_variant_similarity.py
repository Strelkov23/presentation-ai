from pathlib import Path
import re
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
html = re.sub(r'<script src="([^"]+)"></script>', lambda m: '<script>' + (ROOT / m[1]).read_text().replace('</script', '<\\/script') + '</script>', (ROOT / 'index.html').read_text())
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page()
    page.set_content(html)
    result = page.evaluate("""() => {
      const d=(...body)=>({slides:[{heading:'Тема'}, ...body.map(x=>({heading:'',body:x}))]});
      const a='Экономический рост зависит от инвестиций в производство';
      const b='Рост производительности позволяет увеличить выпуск товаров';
      const base=d(a,b);
      return [
        variantSimilarity(base,base)===1,
        variantSimilarity(base,d(b,a))===1,
        variantSimilarity(base,d('Живописные пейзажи вдохновляют художников','Музыкальные инструменты создают неповторимый звук'))<0.2,
        variantSimilarity(d(''),d(''))===0,
        variantSimilarity(d('Ёлка 123'),d('елка 123'))===1,
        variantSimilarity(base,{slides:[{heading:'Другая обложка'},...base.slides.slice(1)]})===1,
        variantSimilarity(base,d(a,b+' и услуг'))>0.65
      ];
    }""")
    assert all(result), result
    browser.close()
    print('PASS: variant overlap is order-independent, ignores cover, and handles empty and unrelated content')
