from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
import base64, io, re
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
    result=page.evaluate('''()=>{const t=validTheme({...themes[0],art:'editorial'});$('genIcons').checked=false;const slides=Array.from({length:9},(_,i)=>({...blank(),heading:'Аналитический тезис '+(i+1),body:i<6?'Первый аргумент.\\nВторой аргумент.':'Самостоятельный содержательный тезис.',notes:'Заметки',source:'Учебный пример'}));const bank=window.PresentationTemplateGeometry;let r;try{window.PresentationTemplateGeometry=undefined;r=finishNewDeck({theme:t,slides},9,true)}finally{window.PresentationTemplateGeometry=bank}project=r.deck;selected=0;changed();return {r,slides}}''')
    r=result['r'];print(r['report']);assert 'разных редакционных композиций 9,' in r['report'],r['report']
    signatures=[]
    for src,s in zip(result['slides'],r['deck']['slides']):
        assert all(src[k]==s[k] for k in ('heading','body','notes','source'))
        assert s['layout']=='free'
        texts=[o['text'] for o in s['elements'] if o['kind']=='text'];assert all(v in texts for v in [src['heading'],*src['body'].splitlines(),src['source']])
        signatures.append([(o['x'],o['y'],o['w'],o['h'],o['color']) for o in s['elements'] if o['kind']=='rect'])
    assert len({str(s) for s in signatures})==9
    raw=base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'));pr=Presentation(io.BytesIO(raw));assert len(pr.slides)==9
    for src,s in zip(result['slides'],pr.slides):
        texts=[getattr(sh,'text','') for sh in s.shapes];assert all(v in texts for v in [src['heading'],*src['body'].splitlines(),src['source']])
    page.click('#deckReviewOpen');page.locator('#deckReviewDialog').screenshot(path='/mnt/data/Presentation_AI_v55_diversity.png');assert not errors,errors;b.close();print('PASS: nine distinct editorial compositions, source text, no JS errors and PPTX')
