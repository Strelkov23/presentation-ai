from pathlib import Path
import re, io, base64
from playwright.sync_api import sync_playwright
from pptx import Presentation
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    result=p.evaluate("""()=>{const t=themes[0];const bodies=['2024 — Начало исследования\\n2025 — Завершение исследования','1. Сбор данных\\n2. Анализ\\n3. Проверка','Первый тезис\\nВторой тезис\\nТретий тезис'];const slides=bodies.map((body,i)=>{const s={...blank(),heading:['Хронология исследования','Этапы исследования','Тезисы доклада'][i],body,source:'Статья, с. 15',notes:'Исходные заметки'};const n=autoVisualCandidate(s,t);if(!n)throw Error('No candidate');if(!['heading','body','notes','source'].every(k=>s[k]===n[k]))throw Error('Lost original');if(!body.split('\\n').every(row=>n.elements.some(e=>e.kind==='text'&&e.text===row)))throw Error('Lost visible row');return n});project=validate({theme:t,slides});selected=0;changed();return {timeline:slides[0].elements,process:slides[1].elements,cards:slides[2].elements,quality:presentationQualityReport(project)}}""")
    assert sum(e['kind']=='ellipse' for e in result['timeline'])==2,result
    assert not any(e['kind']=='rightArrow' for e in result['timeline'])
    assert sum(e['kind']=='rightArrow' for e in result['process'])==2,result
    assert any(e['kind']=='roundRect' and e['w']==88 for e in result['cards'])
    assert not any('обрезается' in w or 'наложение' in w for s in result['quality']['slides'] for w in s['warnings']),result['quality']
    ppt=Presentation(io.BytesIO(base64.b64decode(p.evaluate('async()=>await makePptx().write({outputType:"base64"})'))))
    assert len(ppt.slides)==3
    assert any(getattr(sh,'text','')=='3. Проверка' for sh in ppt.slides[1].shapes)
    b.close()
    print('PASS: timeline rail, horizontal sequence, asymmetric cards, original text and native PPTX')
