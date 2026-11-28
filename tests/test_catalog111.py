from pathlib import Path
import base64, io, re
from playwright.sync_api import sync_playwright
from pptx import Presentation
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
ids=['gallerytriptych','singlefocus','mapstory','museumobject','safetybrief','glossary','skillpractice','productstory','resourceguide','teamintro','discussion','photodiary','manifesto']
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    p.click('#studioTemplateOpen')
    assert p.locator('#studioTemplateGrid button').count()==100
    n=p.evaluate('project.slides.length')
    geometries=[]
    for id in ids:
        p.locator(f'[data-studio-template={id}]').click()
        s=p.evaluate('slide()')
        assert s['layout']=='free' and 5<=len(s['elements'])<=40
        geometries.append(tuple((e['kind'],e['x'],e['y'],e['w'],e['h']) for e in s['elements']))
        assert p.evaluate('slide().elements.every(o=>o.x+o.w<=100.001&&o.y+o.h<=100.001)')
        warnings=p.evaluate('presentationQualityReport({theme:project.theme,slides:[slide()]}).slides[0].warnings')
        assert not any('обрезается' in w or 'наложение' in w for w in warnings),(id,warnings)
    assert len(set(geometries))==13
    raw=base64.b64decode(p.evaluate('async()=>await makePptx().write({outputType:"base64"})'))
    assert len(Presentation(io.BytesIO(raw)).slides)==n+13
    b.close()
    print('PASS: thirteen new editable compositions, geometry, layout and PPTX')
