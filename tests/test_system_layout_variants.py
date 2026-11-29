"""Real Chromium: coordinated layout alternatives and editable PowerPoint."""
import base64, io
from playwright.sync_api import sync_playwright
from pptx import Presentation
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    result=page.evaluate(r"""()=>{
      const ids=['system-journal','system-studio','system-academic','system-brief','system-atlas'];
      return ids.map(id=>{
        const t=validTheme(themes.find(t=>t.id===id));
        const source={...blank(),layout:'body',heading:'Природная среда',body:'Леса и реки\nЖивотные и растения\nКлимат и почва',source:'Учебный материал',notes:'Доклад',theme:t};
        const before=JSON.stringify(source);
        const variants=[0,1,2,3].map(v=>systemComposition(source,t,1,v)).filter(Boolean);
        const geometry=s=>JSON.stringify(s.elements.filter(e=>e.kind==='text').map(e=>[e.x,e.y,e.w,e.h]));
        const intact=variants.every(s=>['heading','body','notes','source','kicker'].every(k=>s[k]===source[k])&&isSafeVisualTransformation(source,s));
        const manual=slideCompositionOptions(source,1,t).filter(o=>o.label.startsWith('Фирменная'));
        return {id,count:variants.length,unique:new Set(variants.map(geometry)).size,intact,manual:manual.length,unchanged:before===JSON.stringify(source),deck:{theme:t,slides:variants}};
      });
    }""")
    for item in result:
        assert item['count']>=3 and item['unique']>=3 and item['intact'] and item['unchanged'],item['id']
        assert item['manual']>=2,item['id']
        page.evaluate('(deck)=>{project=validate(deck);selected=0;changed()}',item['deck'])
        raw=base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'))
        exported=Presentation(io.BytesIO(raw))
        assert len(exported.slides)==item['count']
        for slide in exported.slides:
            text='\n'.join(getattr(shape,'text','') for shape in slide.shapes)
            assert all(v in text for v in ['Природная среда','Леса и реки','Животные и растения','Климат и почва','Учебный материал']),item['id']
    browser.close()
    print('PASS: coordinated variants across five systems, manual choices, native PPTX content')
