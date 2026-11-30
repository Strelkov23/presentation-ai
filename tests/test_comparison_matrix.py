"""Comparison matrix browser and native PowerPoint regression."""
import base64, io
from playwright.sync_api import sync_playwright
from pptx import Presentation
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(editor_html())
    result=page.evaluate(r"""()=>{
      const theme=themes.find(t=>t.id==='science');
      const s={...blank(),layout:'body',heading:'Сравнение проектов',body:'Критерий | Проект А | Проект Б\nСтоимость | 120 тыс. ₽ | 150 тыс. ₽\nСрок | 3 месяца | 2 месяца\nДоступность | Да | Да',source:'Учебный пример',notes:'Доклад'};
      project=validate({theme,slides:[s]});selected=0;changed();
      const original=slide(),before=JSON.stringify(project),opts=autoVisualOptions(original,theme);
      const next=opts[0]?.slide;
      const lost=next&&{...next,elements:next.elements.filter(e=>!(e.kind==='text'&&e.group==='matrix-3-1'))};
      return {next,keys:opts.map(o=>o.styleKey),safe:!!next&&isSafeVisualTransformation(original,next),rejectLoss:!!lost&&!isSafeVisualTransformation(original,lost),unchanged:before===JSON.stringify(project)};
    }""")
    assert result['safe'] and result['rejectLoss'] and result['unchanged'],result
    assert 'matrix:adaptive' in result['keys'] and 'matrix:classic' in result['keys'],result
    page.evaluate('(s)=>{project=validate({...project,slides:[s]});selected=0;changed()}',result['next'])
    raw=base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'))
    ppt=Presentation(io.BytesIO(raw))
    texts=[getattr(sh,'text','') for sh in ppt.slides[0].shapes]
    assert texts.count('Да')==2,texts
    assert all(v in texts for v in ['Критерий','Проект А','Проект Б','Стоимость','120 тыс. ₽','150 тыс. ₽','Срок','3 месяца','2 месяца','Доступность','Учебный пример']),texts
    assert not errors,errors
    browser.close()
    print('PASS: matrix compositions, duplicate-cell preservation, native PPTX')
