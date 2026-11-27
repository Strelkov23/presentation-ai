from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
from pptx import Presentation
import io,base64,re,json
root=Path(__file__).resolve().parents[1]
buf=io.BytesIO();Image.new('RGB',(768,512),'#3a8b99').save(buf,format='JPEG');data='data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()
def inline(m):
 js=(root/m[1]).read_text()
 if m[1]=='imagegen.js':js=js.replace("location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname)",'true')
 return '<script>'+js.replace('</script','<\\/script')+'</script>'
html=re.sub(r'<script src="([^\"]+)"></script>',inline,(root/'index.html').read_text())
bridge='''window.fetch=async (path,options={})=>{if(path==='/api/image/status')return {ok:true,json:async()=>({ready:true})};if(path==='/api/image/generate'){window.sent=JSON.parse(options.body);return {ok:true,json:async()=>({image:IMAGE,width:768,height:512,seed:42})}}throw Error('Unexpected request')};'''.replace('IMAGE',json.dumps(data))
html=html.replace('<script>', '<script>'+bridge+'</script><script>',1)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});page.set_default_timeout(5000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
 page.evaluate('''()=>{project=validate({theme:themes[1],slides:[{...blank(),heading:'Промышленность',body:'Производство',source:'Статья, с. 15',notes:'Доклад'},{...blank(),layout:'chart',heading:'Динамика',body:'2024 | 20'}]});selected=0;changed();window.before=JSON.stringify(project)}''')
 page.click('[data-tool=upload]');page.click('#imageGenOpen');assert 'Промышленность' in page.input_value('#igPrompt');page.click('#igRun');page.wait_for_function("!document.getElementById('igInsert').disabled");assert page.evaluate('JSON.stringify(project)===window.before');assert page.input_value('#igSeed')=='42';page.click('#igInsert');assert page.evaluate('slide().layout==="image" && slide().imageAlt.includes("Синтетическая") && slide().source==="Статья, с. 15" && slide().notes==="Доклад"');page.click('#undo');assert page.evaluate('JSON.stringify(project)===window.before');page.click('#redo')
 page.click('#imageGenOpen');page.click('#igRun');page.wait_for_function("!document.getElementById('igInsert').disabled");page.click('#igInsert');assert 'защищён' in page.locator('#igStatus').inner_text();page.click('#igNew');assert page.evaluate('project.slides.length===3 && slide().layout==="free" && slide().elements[0].kind==="photo"');raw=page.evaluate("async()=>await makePptx().write({outputType:'base64'})");p=Presentation(io.BytesIO(base64.b64decode(raw)));assert len(p.slides)==3;assert all(any(s.shape_type==13 for s in p.slides[i].shapes) for i in [0,1]);assert not errors,errors;b.close();print('PASS: image generator UI and PPTX, simulated model')
