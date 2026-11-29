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
    equal=page.evaluate("""()=>{
      const objects=validElements([
        {kind:'rect',x:5,y:5,w:10,h:8,group:'a'},
        {kind:'text',x:15,y:5,w:10,h:8,font:24,text:'Текст',group:'a'},
        {kind:'rect',x:40,y:20,w:30,h:12},
        {kind:'rect',x:82,y:5,w:10,h:8},
        {kind:'rect',x:31,y:6,w:3,h:5}
      ]);
      const frozen=JSON.stringify(objects);
      const candidate=equalSizeCandidate(objects,[0,1,2],'both');
      const a=candidate?.elements;
      return {
        group:!!a&&a[0].x===5&&a[0].w===15&&a[1].x===20&&a[1].w===15&&a[0].h===12&&a[1].h===12&&a[1].font===24&&a[1].text==='Текст'&&a[1].group==='a',
        unchanged:JSON.stringify(objects)===frozen&&JSON.stringify(a?.[3])===JSON.stringify(objects[3]),
        overflow:equalSizeCandidate(objects,[2,3],'width')===null,
        incomplete:equalSizeCandidate(objects,[0,2],'width')===null,
        locked:equalSizeCandidate(objects.map((o,i)=>i===2?{...o,locked:true}:o),[0,1,2],'width')===null,
        warned:candidate?.newOverlap===true,
        single:equalSizeCandidate(objects,[0,1],'height')===null
      };
    }""")
    assert all(equal.values()),equal
    page.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),layout:'free',elements:validElements([
        {kind:'rect',x:5,y:5,w:12,h:10},
        {kind:'rect',x:45,y:40,w:20,h:15}
      ])}]});selected=0;refresh();changed();
      document.getElementById('selectAllObjects').click();
    }""")
    page.locator('[data-equal-size=width]').click()
    assert page.evaluate("project.slides[0].elements.every(o=>o.w===20)")
    assert page.evaluate("project.slides[0].elements[0].h===10")
    page.click('#undo')
    assert page.evaluate("project.slides[0].elements[0].w===12")
    browser.close()
    print('PASS: precise group transform, proportion lock, font scaling and invalid geometry rejection')
