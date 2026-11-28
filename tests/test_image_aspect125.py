from pathlib import Path
import re,base64,io
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
def bitmap(w,h):
    buf=io.BytesIO();Image.new('RGB',(w,h),'#3a8b99').save(buf,format='JPEG')
    return 'data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    for w,h in [(320,480),(480,320),(480,480)]:
        data=bitmap(w,h)
        r=p.evaluate("""data=>{const s={...blank(),layout:'image',heading:'Природа',body:'Лес и растения',notes:'Доклад',source:'Архив',image:data,imageAlt:'Лес'};const t=themes[0];return creationImageAlternatives(s,t,0).filter(x=>x.label.startsWith('По пропорциям')).map(x=>({slide:x.slide,quality:presentationQualityReport({theme:t,slides:[x.slide]})}))}""",data)
        assert len(r)>=2,(w,h,r)
        for option in r:
            s=option['slide']
            photo=next(o for o in s['elements'] if o['kind']=='photo')
            assert abs(photo['w']*16/(photo['h']*9)-w/h)<0.001,(w,h,photo)
            assert photo['image']==data and photo['alt']=='Лес'
            assert s['body']=='Лес и растения' and s['notes']=='Доклад' and s['source']=='Архив'
            assert option['quality']['flagged']==0
    b.close()
    print('PASS: aspect-aware editable photo frames, portrait, square and landscape without cropping')
