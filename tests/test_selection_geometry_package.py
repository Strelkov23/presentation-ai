from pathlib import Path
import re
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
html = re.sub(r'<script src="([^"]+)"></script>', lambda m: '<script>' + (ROOT / m[1]).read_text().replace('</script', '<\\/script') + '</script>', (ROOT / 'index.html').read_text())
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
    page.set_content(html)
    page.evaluate("""() => {
      project=validate({theme:themes[0],slides:[{...blank(),layout:'free',elements:validElements([
        {kind:'text',text:'Заголовок',x:10,y:10,w:20,h:10,font:24,group:'test'},
        {kind:'rect',x:40,y:20,w:10,h:10,group:'test'}
      ])}]});selected=0;refresh();
      window.oldGeometry=JSON.stringify(project.slides[0].elements);
      document.getElementById('selectAllObjects').click();
      document.getElementById('selectionGeometry').open=true;
    }""")
    page.fill('#selectionX','20')
    page.fill('#selectionY','25')
    page.fill('#selectionW','60')
    page.check('#selectionScaleText')
    page.click('#selectionGeometryApply')
    assert page.evaluate("""() => {
      const [a,b]=project.slides[0].elements;
      return a.x===20 && a.y===25 && a.font===36 && b.x===65 && b.y===40 && a.group===b.group;
    }""")
    page.fill('#selectionX','80')
    page.click('#selectionGeometryApply')
    assert page.evaluate("project.slides[0].elements[0].x===20")
    assert page.locator('#selectionGeometryStatus').inner_text()
    assert page.evaluate("""() => {
      const a=project.slides[0].elements;
      return transformSelectionGeometry([{...a[0],locked:true},a[1]],{x:0,y:0,w:40,h:20})===null;
    }""")
    browser.close()
    print('PASS: precise group transform, proportion lock, font scaling and invalid geometry rejection')
