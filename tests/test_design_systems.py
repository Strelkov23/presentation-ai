"""Verify five distinct editable design systems and preserve all text in PPTX."""
import base64,io
from playwright.sync_api import sync_playwright
from pptx import Presentation
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    result=p.evaluate("""()=>{
      const ids=['system-journal','system-studio','system-academic','system-brief','system-atlas'];
      const src=[{...blank(),layout:'title',heading:'История Госплана',body:'Принципы экономического планирования'},
        {...blank(),heading:'Координация',body:'Согласование ресурсов и потребностей'},
        {...blank(),heading:'Задачи планирования',body:'Определение приоритетов\\nСопоставление ресурсов'},
        {...blank(),heading:'Методы и ограничения',body:'Сбор данных\\nПроверка расчётов\\nКорректировка решений'}];
      return ids.map(id=>{
        const t=validTheme(themes.find(t=>t.id===id)),deck=validate({theme:t,slides:src});
        const styled=deck.slides.map((s,i)=>systemComposition({...s,theme:t},t,i));
        const finished=finishNewDeck(deck,4,true,{rhythm:'varied'}).deck;
        return {id,styled,finished,source:deck.slides};
      });
    }""")
    geometries=[]
    for r in result:
        assert all(r['styled']),r['id']
        for before,after in zip(r['source'],r['styled']):
            assert before['heading']==after['heading'] and before['body']==after['body']
            assert after['layout']=='free'
            assert len(after['elements'])<=40
        geometries.append(tuple((e['kind'],e['x'],e['y'],e['w'],e['h']) for e in r['styled'][0]['elements']))
        assert r['finished']['theme']['id']==r['id']
        p.evaluate('(d)=>{project=validate(d);selected=0;changed()}',r['finished'])
        raw=base64.b64decode(p.evaluate('async()=>await makePptx().write({outputType:"base64"})'))
        exported=Presentation(io.BytesIO(raw))
        assert len(exported.slides)==4
        assert 'История Госплана' in '\\n'.join(getattr(s,'text','') for s in exported.slides[0].shapes)
    assert len(set(geometries))==5
    browser.close()
    print('PASS: five separate design systems, preserved content and native PPTX')
