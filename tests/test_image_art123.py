from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page()
    p.set_content(html)
    r=p.evaluate("""()=>{const slide={heading:'Тема',body:'Длинное описание '.repeat(100)},theme=themes[0];return ['story','research','product'].map(g=>creationImageArtDirection(slide,theme,'auto',g,'portrait')).concat([creationImageArtDirection(slide,theme,'abstract','research','square')])}""")
    assert [v['style'] for v in r]==['painterly','technical','photo','abstract']
    assert [v['shape'] for v in r]==['portrait','portrait','portrait','square']
    assert all(len(v['prompt'])<=800 and v['prompt'].endswith('No text, numbers, logos or charts.') and 'not documentary evidence' in v['prompt'] for v in r),r
    assert p.locator('#creationImageStyle').input_value()=='auto'
    assert p.locator('#creationImageShape').input_value()=='landscape'
    b.close()
    print('PASS: consistent genre-specific illustration direction, format and prompt budget')
