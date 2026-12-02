from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
import base64,io,re
root=Path(__file__).resolve().parents[1]
def bitmap(i):
    buf=io.BytesIO();Image.new('RGB',(480,320),(30+i*20,100,150)).save(buf,format='JPEG')
    return 'data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()
data=[bitmap(i) for i in range(10)]
assert len(set(data))==10
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    p.click('#generate')
    p.select_option('#creationImages','library')
    p.select_option('#creationImageCount','4')
    p.evaluate("""img=>{window.sample=validate({theme:themes[0],slides:Array.from({length:10},(_,i)=>({...blank(),heading:'Тема '+i,body:'Короткое объяснение '+i}))});window.creationLibraryAssets=async()=>Array.from({length:10},(_,i)=>({id:String(i),name:'Тема '+i,tags:'тема',data:img[i]}));window.creationLibraryRank=(s,assets)=>({choice:{a:assets.find(a=>a.name===s.heading)},reason:'test'});window.pending=reviewCreationImages(sample)}""",data)
    p.wait_for_function("!document.getElementById('creationImageAccept').disabled")
    ids=p.locator('#creationImageList [data-slide-index]').evaluate_all('nodes=>nodes.map(n=>Number(n.dataset.slideIndex))')
    assert ids==[0,3,5,8],ids
    p.click('#creationImageSkip')
    assert p.evaluate('async()=> (await pending).deck.slides.every(s=>!s.image)')
    p.select_option('#creationImageDistribution','sequential')
    p.select_option('#creationImageCount','2')
    p.evaluate('()=>{window.pending=reviewCreationImages(sample)}')
    p.wait_for_function("!document.getElementById('creationImageAccept').disabled")
    ids=p.locator('#creationImageList [data-slide-index]').evaluate_all('nodes=>nodes.map(n=>Number(n.dataset.slideIndex))')
    assert ids==[0,1],ids
    p.click('#creationImageAccept')
    assert p.evaluate('async()=> (await pending).deck.slides.filter(s=>s.image).length')==2
    b.close()
    print('PASS: configurable image count, spread and sequential positions, review order, non-destructive skip')
