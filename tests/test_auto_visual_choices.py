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
      const s={...blank(),layout:'body',heading:'Природа',body:'Среда: лес\\nПитание: ягоды',notes:'Заметки',source:'Учебный материал'};
      project=validate({theme:themes[0],slides:[s]});selected=0;refresh();
      window.originalVisualDeck=JSON.stringify(project);
      const opts=autoVisualOptions(project.slides[0],project.theme);
      window.chosenVisual=opts[1]?.slide;
      return {count:opts.length,unique:new Set(opts.map(o=>JSON.stringify(o.slide.elements))).size,
        intact:opts.every(o=>['heading','body','notes','source'].every(k=>o.slide[k]===s[k])),
        unchanged:JSON.stringify(project)===originalVisualDeck};
    }""")
    assert result['count']>=2 and result['count']==result['unique'] and result['intact'] and result['unchanged'], result
    page.evaluate("document.getElementById('autoVisualOpen').click()")
    page.locator('.autoVisualChoice').select_option('1')
    assert page.evaluate("JSON.stringify(project)===originalVisualDeck")
    page.click('#autoVisualApply')
    assert page.evaluate("JSON.stringify(project.slides[0])===JSON.stringify(chosenVisual)")
    browser.close()
    print('PASS: unique choices, non-destructive preview, selected layout applied')
