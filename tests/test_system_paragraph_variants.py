"""Each coordinated style has distinct editable one-paragraph compositions."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    result=p.evaluate("""()=>{
      const ids=['system-journal','system-studio','system-academic','system-brief','system-atlas'];
      return ids.map(id=>{
        const t=validTheme(themes.find(v=>v.id===id));
        const s={...blank(),heading:'Ключевой принцип',body:'Планирование связывает потребности с доступными ресурсами.',source:'Учебный пример',theme:t};
        return {id,variants:[1,2,3].map(i=>systemComposition(s,t,i)),source:s};
      });
    }""")
    for group in result:
        variants=group['variants']
        assert all(variants),group['id']
        geometries=set()
        for v in variants:
            assert v['layout']=='free'
            assert v['body']==group['source']['body']
            assert v['heading']==group['source']['heading']
            assert v['source']==group['source']['source']
            assert any(o['kind']=='text' and o['text']==v['body'] for o in v['elements'])
            geometries.add(tuple((o['kind'],o['x'],o['y'],o['w'],o['h']) for o in v['elements']))
        assert len(geometries)==3,group['id']
    browser.close()
    print('PASS: fifteen distinct paragraph compositions, original content and editable native elements')
