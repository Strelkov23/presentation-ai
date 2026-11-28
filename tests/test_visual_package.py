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
      const bodies=['1900 — открытие\\n1920 — развитие','1. Подготовка\\n2. Выполнение','Первый тезис\\nВторой тезис\\nТретий тезис','Среда: лес\\nПитание: ягоды'];
      const make=body=>({...blank(),layout:'body',heading:'Тема',body,notes:'Заметки',source:'Учебный материал'});
      project=validate({theme:themes[0],slides:bodies.map(make)});selected=1;refresh();
      window.originalPackageDeck=JSON.stringify(project);
      return project.slides.map(s=>{
        const opts=autoVisualOptions(s,project.theme);
        return {count:opts.length,unique:new Set(opts.map(o=>JSON.stringify(o.slide.elements))).size,
          safe:opts.every(o=>isSafeVisualTransformation(s,o.slide)),
          intact:opts.every(o=>['heading','body','notes','source'].every(k=>o.slide[k]===s[k]))};
      });
    }""")
    assert all(r['count']>=2 and r['count']==r['unique'] and r['safe'] and r['intact'] for r in result), result
    page.evaluate("document.getElementById('autoVisualOpen').click()")
    page.get_by_role('button',name='Снять выбор',exact=True).click()
    assert page.locator('#autoVisualApply').is_disabled()
    page.get_by_role('button',name='Только текущий слайд',exact=True).click()
    assert page.locator('#autoVisualList input:checked').count()==1
    assert page.locator('#autoVisualList input:checked').get_attribute('data-index')=='1'
    assert page.evaluate("JSON.stringify(project)===originalPackageDeck")
    page.click('#autoVisualApply')
    assert page.evaluate("""() => {
      const before=JSON.parse(originalPackageDeck);
      return project.slides[1].layout==='free' && [0,2,3].every(i=>JSON.stringify(project.slides[i])===JSON.stringify(before.slides[i]));
    }""")
    browser.close()
    print('PASS: safe infographic alternatives and bulk selection preserve untouched slides')
