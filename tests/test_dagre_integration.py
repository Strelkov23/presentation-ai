"""Real bundled Dagre, browser graph layout, native export, and safe fallback."""
import base64, io
from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
from browser_harness import editor_html
ROOT=Path(__file__).resolve().parents[1]
assert (ROOT/'vendor/dagre.min.js.LEGAL.txt').is_file()
assert (ROOT/'vendor/graphlib-LICENSE.txt').is_file()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    result=page.evaluate(r"""()=>{
      const rows=[{from:'Цех А',label:'передаёт',to:'Склад'},{from:'Цех Б',label:'поставляет',to:'Склад'}];
      const geometry=presentationConvergentGeometry(rows);
      const input=rows.map(r=>r.from+' → '+r.label+' → '+r.to).join('\n');
      const theme=themes.find(t=>t.id==='science');
      const source={...blank(),heading:'Поток продукции',body:input,source:'Учебный пример',notes:'Доклад'};
      project=validate({theme,slides:[source]});selected=0;changed();
      const next=explicitDiagramCandidate(slide(),theme);
      const texts=next?.elements.filter(e=>e.kind==='text').map(e=>e.text)||[];
      const saved=JSON.stringify(project);
      return {version:dagre.version,geometry,missing:presentationConvergentGeometry(rows,null)===null,
              unsupported:presentationConvergentGeometry([{...rows[0],to:'Другой'},rows[1]])===null,
              texts,shared:texts.filter(x=>x==='Склад').length,
              arrows:next?.elements.filter(e=>e.kind==='rightArrow').length,
              intact:next&&isSafeVisualTransformation(slide(),next)&&next.notes==='Доклад',
              unchanged:JSON.stringify(project)===saved,next};
    }""")
    assert result['version']=='2.0.0'
    assert result['geometry'] and result['missing'] and result['unsupported']
    assert result['shared']==1 and result['arrows']==1 and result['intact'] and result['unchanged'],result
    page.evaluate('(s)=>{project=validate({...project,slides:[s]});selected=0;changed()}',result['next'])
    raw=base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'))
    ppt=Presentation(io.BytesIO(raw))
    texts=[getattr(sh,'text','') for sh in ppt.slides[0].shapes]
    assert texts.count('Склад')==1 and all(v in texts for v in ['Цех А','Цех Б','передаёт','поставляет','Учебный пример'])
    browser.close()
    print('PASS: vendored Dagre 2.0.0, shared target, grounded labels, native editable export')
