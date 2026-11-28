from playwright.sync_api import sync_playwright
from browser_harness import editor_html
from pptx import Presentation
from io import BytesIO
import base64

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    result=page.evaluate("""async () => {
      const cases=[
        ['body',Array.from({length:9},(_,i)=>'Тезис '+(i+1)).join('\\n')],
        ['process','А | Б\\nВ | Г\\nД | Е\\nЖ | З\\nИ | К'],
        ['comparison','Первая\\n---\\nВторая\\n---\\nТретья'],
        ['chart','А | 1\\nБ | неизвестно']
      ];
      project=validate({theme:themes[0],slides:cases.map(([layout,body])=>({...blank(),layout,body,heading:'Проверка',notes:'Доклад',source:'Источник'}))});
      const before=JSON.stringify(project),diag=[];
      const previews=project.slides.map((s,i)=>{const a=renderSlide(s,i);return a.dataset.layoutFallback==='true'&&a.querySelector('.content').textContent===s.body});
      const raw=await makePptx(diag).write({outputType:'base64'});
      return {previews,diag,raw,bodies:project.slides.map(s=>s.body),unchanged:JSON.stringify(project)===before};
    }""")
    assert all(result['previews']) and result['unchanged'],result['previews']
    assert all(any(w['slide']==i and 'полный исходный текст' in w['message'] for w in result['diag']) for i in range(1,5)),result['diag']
    ppt=Presentation(BytesIO(base64.b64decode(result['raw'])))
    assert len(ppt.slides)==4
    for slide,body in zip(ppt.slides,result['bodies']):
        assert any(getattr(shape,'text','').replace('\x0b','\n')==body for shape in slide.shapes),body
    browser.close()
    print('PASS: fallback preview and PPTX retain full original text')
