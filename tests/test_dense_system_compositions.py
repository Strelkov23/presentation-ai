"""Real Chromium: editable dense compositions, distinct geometry, PPTX text retention."""
from playwright.sync_api import sync_playwright
from pptx import Presentation
from browser_harness import editor_html
import base64, io

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    results=page.evaluate(r"""()=>{
      const ids=['system-journal','system-studio','system-academic','system-brief','system-atlas'];
      const rows=['Леса и реки','Климат и почва','Животные и растения','Качество воды','Охрана природы','Ресурсы региона'];
      return ids.map(id=>{
        const theme=validTheme(themes.find(t=>t.id===id)),slides=[],counts=[];
        for(const n of [4,5,6]){
          const source={...blank(),heading:'Природная среда',body:rows.slice(0,n).join('\n'),notes:'Заметки',source:'Учебный материал',theme};
          const before=JSON.stringify(source);
          const variants=[0,1,2].map(v=>systemComposition(source,theme,1,v)).filter(Boolean);
          const geom=s=>JSON.stringify(s.elements.filter(e=>e.kind==='text').map(e=>[e.x,e.y,e.w,e.h]));
          const intact=variants.every(s=>isSafeVisualTransformation(source,s)&&s.elements.length<=40&&s.notes===source.notes&&s.source===source.source);
          const manual=slideCompositionOptions(source,1,theme).filter(x=>x.label.startsWith('Фирменная'));
          counts.push({n,count:variants.length,unique:new Set(variants.map(geom)).size,intact,manual:manual.length,unchanged:JSON.stringify(source)===before});
          slides.push(...variants);
        }
        const ordered={...blank(),heading:'Этапы',body:'1. Первый\n2. Второй\n3. Третий\n4. Четвёртый'};
        return {id,counts,deck:{theme,slides},ordered:systemComposition(ordered,theme,1)===null};
      });
    }""")
    for item in results:
        assert item['ordered'],item['id']
        for c in item['counts']:
            assert c['count']>=2 and c['unique']>=2 and c['manual']>=2 and c['intact'] and c['unchanged'],(item['id'],c)
        page.evaluate('(deck)=>{project=validate(deck);selected=0;changed()}',item['deck'])
        ppt=Presentation(io.BytesIO(base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'))))
        assert len(ppt.slides)==len(item['deck']['slides'])
        for source,slide in zip(item['deck']['slides'],ppt.slides):
            text='\n'.join(getattr(shape,'text','') for shape in slide.shapes)
            assert all(v in text for v in ['Природная среда','Учебный материал',*source['body'].splitlines()]),item['id']
    browser.close()
    print('PASS: dense coordinated layouts across five systems, geometry, numbering protection and native PPTX')
