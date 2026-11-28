from pathlib import Path
import base64, io, re
from playwright.sync_api import sync_playwright
from pptx import Presentation
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
ids=['chapter','lessoncheck','criteria','brief','range','takeaways']
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    p.click('#studioTemplateOpen')
    assert p.locator('#studioTemplateGrid button').count()==100
    p.locator('[data-favorite-template=chapter]').check()
    p.locator('[data-favorite-template=range]').check()
    p.check('#studioFavoriteOnly')
    assert p.locator('#studioTemplateGrid button').count()==2
    p.fill('#studioSearch','доклада маршрут')
    assert p.locator('#studioTemplateGrid button').count()==1
    p.fill('#studioSearch','')
    p.uncheck('#studioFavoriteOnly')
    assert p.locator('#studioTemplateGrid button').count()==100
    n=p.evaluate('project.slides.length')
    geometries=[]
    for id in ids:
        p.locator(f'[data-studio-template={id}]').click()
        s=p.evaluate('slide()')
        assert s['layout']=='free' and 5<=len(s['elements'])<=40
        geometries.append(tuple((e['kind'],e['x'],e['y'],e['w'],e['h']) for e in s['elements']))
        warnings=p.evaluate('presentationQualityReport({theme:project.theme,slides:[slide()]}).slides[0].warnings')
        assert not any('обрезается' in w or 'наложение' in w for w in warnings),(id,warnings)
    assert len(set(geometries))==6
    raw=base64.b64decode(p.evaluate('async()=>await makePptx().write({outputType:"base64"})'))
    assert len(Presentation(io.BytesIO(raw)).slides)==n+6
    b.close()
    print('PASS: six new compositions, favorites, multiword search, editable PPTX')
