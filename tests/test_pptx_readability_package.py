from pathlib import Path
import re
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
html = re.sub(r'<script src="([^"]+)"></script>', lambda m: '<script>' + (ROOT / m[1]).read_text().replace('</script', '<\\/script') + '</script>', (ROOT / 'index.html').read_text())
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(html)
    result = page.evaluate("""() => {
      project=validate({theme:themes[0],slides:[
        {...blank(),layout:'body',heading:'Тема',body:'Длинное описание '.repeat(30),notes:'Заметки'},
        {...blank(),layout:'free',heading:'Свободный слайд',elements:validElements([
          {kind:'text',text:'Длинное описание '.repeat(15),x:10,y:30,w:10,h:5,font:24,color:'#111111'},
          {kind:'text',text:'Скрытый объект '.repeat(12),hidden:true,x:20,y:30,w:10,h:5,font:24,color:'#111111'}
        ])}
      ]});
      const before=JSON.stringify(project),diagnostics=[];
      const ppt=makePptx(diagnostics);
      return {warnings:diagnostics,unchanged:JSON.stringify(project)===before,
        objectFont:project.slides[1].elements[0].font,hasWriter:typeof ppt.writeFile==='function'};
    }""")
    assert result['unchanged'] and result['objectFont']==24 and result['hasWriter'], result
    assert {row['slide'] for row in result['warnings']}=={1,2}, result
    browser.close()
    print('PASS: PowerPoint readability diagnostics preserve the original project and freeform font')
