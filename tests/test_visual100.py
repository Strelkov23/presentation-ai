from pathlib import Path
import re, json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    r=p.evaluate("""()=>{const t=validTheme({...themes[0],art:'editorial'});const rows=[{...blank(),heading:'Сравнение',layout:'comparison',body:'Контрольная группа: 32 человека\\nЭкспериментальная группа: 32 человека'},{...blank(),heading:'Процесс',layout:'process',body:'Подготовка\\nПроверка'}];const out=finishNewDeck({theme:t,slides:rows},2,true);return {out,quality:presentationQualityReport(out.deck)}}""")
    assert all(s['layout'] not in ['comparison','process'] for s in r['out']['deck']['slides']),r
    assert 'Контрольная группа: 32 человека' in r['out']['deck']['slides'][0]['body']
    assert not any('двух колонок' in w for s in r['quality']['slides'] for w in s['warnings'])
    variants=p.evaluate("""()=>{const t=validTheme({...themes[0],art:'editorial'});const one={...blank(),heading:'Главная мысль',body:'Короткий тезис'};const two={...one,body:'Первый тезис\\nВторой тезис'};return [editorialCandidate(one,t,3),editorialCandidate(one,t,4),editorialCandidate(two,t,6),editorialCandidate(two,t,7)]}""")
    assert all(v and v['layout']=='free' for v in variants),variants
    signatures={json.dumps([(o['kind'],o['x'],o['y'],o['w'],o['h']) for o in v['elements']]) for v in variants}
    assert len(signatures)==4
    b.close()
    print('PASS: malformed semantic layout recovery and four distinct editable editorial compositions')
