"""Browser regression for the offline editing and export paths introduced in 0.60."""
import base64
import io
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
from pptx import Presentation
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]


def fixture_logo():
    image = Image.new('RGBA', (96, 96), 'white')
    draw = ImageDraw.Draw(image)
    draw.rectangle((16, 16, 79, 79), fill='black')
    draw.rectangle((28, 28, 67, 67), fill='white')
    image.putpixel((0, 0), (255, 255, 255, 0))
    out = io.BytesIO()
    image.save(out, format='PNG')
    return out.getvalue()


def check_editor(page):
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.click('#brandOpen')
    page.fill('#brandName', 'Кафедра экономики')
    page.locator('#brandLogoFile').set_input_files(
        {'name': 'mark.png', 'mimeType': 'image/png', 'buffer': fixture_logo()})
    page.wait_for_selector('#brandLogoPreview:visible')
    page.click('#brandSave')
    kit_id = page.input_value('#brandSelect')
    assert kit_id.startswith('brand-')
    with page.expect_download() as downloaded:
        page.click('#brandExport')
    kit = json.loads(Path(downloaded.value.path()).read_text())
    assert kit['logo'].startswith('data:image/png')
    page.click('#brandLogoRemove')
    page.locator('#brandFile').set_input_files(
        {'name': 'kit.json', 'mimeType': 'application/json', 'buffer': json.dumps(kit).encode()})
    page.wait_for_selector('#brandLogoPreview:visible')
    page.click('#brandCover')
    assert page.locator('#stage .freephoto').count() == 1
    page.click('#undo')
    assert page.evaluate('project.slides.length') == 4
    page.click('#redo')
    page.click('#brandOpen')
    page.select_option('#brandSelect', kit_id)
    page.click('#brandLogoInsert')
    assert page.locator('#stage .freephoto').count() == 2
    page.click('#undo')
    page.locator('#stage .freeobj.photo').first.click()
    page.locator('#backgroundOpen').evaluate('b=>b.click()')
    page.wait_for_function("document.querySelector('#backgroundSource').width === 96")
    page.select_option('#backgroundMode', 'point')
    assert page.is_disabled('#backgroundApply')
    box = page.locator('#backgroundSource').bounding_box()
    page.mouse.click(box['x']+box['width']/2, box['y']+box['height']/2)
    page.click('#backgroundApply')
    item = page.evaluate("slide().elements.find(e=>e.kind==='photo')")
    pixels = Image.open(io.BytesIO(base64.b64decode(item['image'].split(',')[1])))
    assert pixels.getpixel((48, 48))[3] == 0 and pixels.getpixel((5, 5))[3] == 255
    assert pixels.getpixel((20, 20))[3] == 255 and item['original'] == kit['logo']

    page.click('[data-tool=elements]')
    page.click('#diagramOpen')
    page.fill('#diagramMaterial', 'План → включает → Выпуск\nПлан → включает → Ресурсы\nРесурсы → включают → Сырьё')
    page.click('#diagramExplicit')
    page.click('#diagramApply')
    nodes = page.evaluate("slide().elements.filter(e=>e.kind==='text' && e.group.startsWith('branch-node-')).map(e=>e.text)")
    assert nodes.count('План') == nodes.count('Ресурсы') == nodes.count('Сырьё') == 1
    assert 'Сырьё' in page.evaluate('slide().notes')
    for body in ['А → x → Б\nБ → y → А', 'А → x → В\nБ → y → В']:
        assert page.evaluate("""body=>{
          const s={...blank(),heading:'Связи',body};
          return explicitDiagramCandidate(s,project.theme).elements.every(e=>!e.group.startsWith('branch-node-'));
        }""", body)

    rows = [('План и факт', 'План: 100\nФакт: 85\nОтклонение: −15'),
            ('Паспорт показателя', 'Определение: Выпуск\nЕдиница: изделие\nМетодика: учёт готовых изделий'),
            ('Сопоставимость рядов', 'До изменения: выборка А\nПосле изменения: выборка Б\nПоправка: общий охват')]
    for heading, body in rows:
        assert page.evaluate("""([heading,body])=>{
          const result=finishNewDeck({theme:project.theme,slides:[{...blank(),heading,body}]},1,true);
          return result.report.includes('научных и экономических макетов 1,') &&
            result.deck.slides[0].elements.some(e=>e.text===body.split('\\n')[2].split(': ')[1])
        }""", [heading, body])

    page.click('#chartOpen')
    page.fill('#chartInput', 'Регион | Отклонение\nСевер | −2,5\nЦентр | 0\nЮг | +5')
    page.click('#chartScan')
    page.click('#chartInsert')
    geometry = page.locator('#stage .track div').evaluate_all(
        "bars=>bars.map(b=>[parseFloat(b.style.left),parseFloat(b.style.width)])")
    # The nice zero-inclusive axis rounds [-2.5, 5] outward to [-4, 6].
    # The negative bar ends at the same zero where the positive bar starts.
    expected_geometry = [(15, 25), (40, 0), (40, 50)]
    assert len(geometry) == len(expected_geometry), geometry
    for actual, expected in zip(geometry, expected_geometry):
        assert all(abs(a - e) < .01 for a, e in zip(actual, expected)), geometry
    assert abs(geometry[0][0] + geometry[0][1] - geometry[2][0]) < .01
    page.click('#audit')
    page.locator('#numberCheck summary').click()
    page.fill('#numberPassage', '[Страница 5]\nСевер: −2,5\nЦентр: 0\nЮг: −5')
    page.click('#numberCompare')
    assert 'отсутствуют в выдержке: 1' in page.inner_text('#numberResults'), page.inner_text('#numberResults')
    assert '+5 · отсутствует' in page.inner_text('#numberResults')
    page.click('#auditClose')
    raw = base64.b64decode(page.evaluate("async()=>await makePptx().write({outputType:'base64'})"))
    if os.getenv('PRESENTATION_TEST_DECK'):
        Path(os.environ['PRESENTATION_TEST_DECK']).write_bytes(raw)
    slides = Presentation(io.BytesIO(raw)).slides
    assert len(slides)==7 and slides[1].shapes[0].shape_type is not None
    cover = slides[1]
    assert any(getattr(shape,'image',None) for shape in cover.shapes)
    assert any(getattr(shape,'text','')=='Ресурсы' for shape in slides[2].shapes)
    chart = next(shape.chart for shape in slides[3].shapes if shape.has_chart)
    assert list(chart.series[0].values) == [-2.5, 0, 5]
    assert chart.value_axis.minimum_scale == -4
    assert chart.value_axis.maximum_scale == 6
    assert chart.value_axis.major_unit == 2
    with ZipFile(io.BytesIO(raw)) as archive:
        workbooks = [p for p in archive.namelist() if p.startswith('ppt/embeddings/') and p.endswith('.xlsx')]
        assert any([r[1] for r in list(load_workbook(io.BytesIO(archive.read(p))).active.values)[1:]] == [-2.5,0,5] for p in workbooks)
    page.click('#motionOpen')
    page.check('#motionReveal')
    page.click('#motionAll')
    with page.expect_download() as html_file:
        page.click('#downloadShow')
    with TemporaryDirectory() as directory:
        html_path=Path(directory)/'show.html'
        html_file.value.save_as(html_path)
        viewer=page.context.new_page()
        network=[]
        viewer.on('request',lambda r: network.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
        viewer.on('pageerror',lambda e: errors.append(str(e)))
        viewer.goto(html_path.as_uri())
        assert viewer.inner_text('#position')=='1 / 7'
        viewer.click('#forward')
        assert viewer.locator('#showstage article:visible .freephoto').evaluate('im=>im.complete && im.naturalWidth===96')
        viewer.keyboard.press('ArrowRight')
        assert 'Ресурсы' in viewer.locator('#showstage article:visible').inner_text()
        viewer.keyboard.press('ArrowRight')
        assert viewer.locator('#showstage article:visible .chartrow').count()==3
        viewer.keyboard.press('ArrowRight')
        assert viewer.locator('#showstage article:visible .unrevealed').count()==4
        viewer.keyboard.press('ArrowRight')
        assert viewer.locator('#showstage article:visible .unrevealed').count()==3
        viewer.keyboard.press('End')
        assert viewer.is_disabled('#forward')
        viewer.set_viewport_size({'width':390,'height':844})
        box=viewer.locator('#showstage article:visible').bounding_box()
        assert box['width']<=391 and abs(box['width']/box['height']-16/9)<.02, box
        assert not network, network
        viewer.close()
    page.set_viewport_size({'width':390, 'height':844})
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
    assert not errors, errors


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM', '/usr/bin/chromium'),args=['--no-sandbox'])
            context = browser.new_context(viewport={'width':1440, 'height':1000})
            page = context.new_page()
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            context.set_offline(True)
            check_editor(page)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print('PASS: offline editing, transparent logo round-trip, tree, economic layouts, signed chart, embedded workbook and mobile width')
