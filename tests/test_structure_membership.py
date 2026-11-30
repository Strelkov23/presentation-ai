"""Membership compositions: real browser layout and native PowerPoint export."""
from pathlib import Path
import base64, io, re
from playwright.sync_api import sync_playwright
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
html = re.sub(r'<script src="([^"]+)"></script>', lambda m: '<script>' + (ROOT / m[1]).read_text().replace('</script', '<\\/script') + '</script>', (ROOT / 'index.html').read_text())
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.set_content(html)
    result = page.evaluate(r"""() => {
      const t=themes[0], s={...blank(),layout:'body',heading:'Структура организации',body:'Отдел анализа\nОтдел разработки\nОтдел контроля',source:'Документ',notes:'Исходные заметки'};
      project=validate({theme:t,slides:[s]});selected=0;refresh();
      const before=JSON.stringify(project), original=project.slides[0];
      const opts=autoVisualOptions(original,project.theme);
      const intact=opts.every(o=>['heading','body','notes','source','kicker'].every(k=>o.slide[k]===original[k])&&lines(original.body).every(row=>o.slide.elements.some(e=>e.kind==='text'&&e.text===row)));
      const native=opts.every(o=>o.slide.elements.every(e=>e.kind!=='photo'&&e.kind!=='rightArrow'&&e.x+e.w<=100.001&&e.y+e.h<=100.001));
      const reject=[
        {...original,heading:'Обзор структуры'},
        {...original,body:'А: 20 кг\nБ: 40 кг'},
        {...original,body:'А → Б\nВ'},
        {...original,body:'А\nа'},
        {...original,body:'А\nБ\nВ\nГ\nД'}
      ].every(v=>classifyAutoVisual(v)!=='structure');
      return {type:classifyAutoVisual(original),keys:opts.map(o=>o.styleKey),intact,native,reject,unchanged:before===JSON.stringify(project)};
    }""")
    assert result['type'] == 'structure', result
    assert 'structure:adaptive' in result['keys'] and 'structure:rows' in result['keys'], result
    assert all(result[k] for k in ('intact','native','reject','unchanged')), result
    page.evaluate("document.getElementById('autoVisualOpen').click()")
    page.locator('#autoVisualList .autoVisualChoice').select_option('1')
    page.click('#autoVisualApply')
    assert page.evaluate("project.slides[0].layout==='free'")
    raw = page.evaluate("async()=>await makePptx().write({outputType:'base64'})")
    deck = Presentation(io.BytesIO(base64.b64decode(raw)))
    texts = [getattr(shape,'text','') for shape in deck.slides[0].shapes]
    assert all(v in texts for v in ['Структура организации','Отдел анализа','Отдел разработки','Отдел контроля','Документ']), texts
    assert not errors, errors
    browser.close()
    print('PASS: membership diagram choices, preserved text, preview, native PPTX')
