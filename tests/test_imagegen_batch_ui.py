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
bridge='''window.calls=0;window.fetch=async(path,options={})=>{if(path==='/api/image/status')return {ok:true,json:async()=>({ready:true})};if(path==='/api/image/generate'){let n=++window.calls;await new Promise(r=>setTimeout(r,150));if(n===2)return {ok:false,json:async()=>({error:'Тестовая ошибка'})};return {ok:true,json:async()=>({image:IMAGE,width:768,height:512,seed:n})}}throw Error('Unexpected request')};'''.replace('IMAGE',json.dumps(data))
html=html.replace('<script>', '<script>'+bridge+'</script><script>',1)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});page.set_default_timeout(7000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
 page.evaluate('''()=>{project=validate({theme:themes[1],slides:[{...blank(),heading:'Первый',body:'Производство',source:'Статья, с. 15',notes:'Доклад'},{...blank(),heading:'Второй',body:'Наука'},{...blank(),heading:'Третий',body:'Образование'},{...blank(),layout:'chart',heading:'Динамика',body:'2024 | 20'},{...blank(),theme:themes[2],heading:'Ручной',body:'Не изменять'}]});selected=0;changed();window.before=JSON.stringify(project)}''')
 page.click('[data-tool=upload]');page.click('#igBatchOpen');assert page.locator('#igBatchList textarea').count()==3;page.click('#igBatchRun');page.wait_for_function("!document.getElementById('igBatchApply').disabled");assert page.evaluate('window.calls===3 && JSON.stringify(project)===window.before');assert 'ошибок: 1' in page.locator('#igBatchStatus').inner_text();page.click('#igBatchApply');assert page.evaluate('project.slides[0].layout==="image" && project.slides[0].source==="Статья, с. 15" && project.slides[0].notes==="Доклад" && project.slides[1].layout==="body" && project.slides[2].layout==="image" && project.slides[3].layout==="chart" && project.slides[4].theme!==null');raw=page.evaluate("async()=>await makePptx().write({outputType:'base64'})");p=Presentation(io.BytesIO(base64.b64decode(raw)));assert all(any(s.shape_type==13 for s in p.slides[i].shapes) for i in [0,2]);page.click('#undo');assert page.evaluate('JSON.stringify(project)===window.before');
 page.click('#igBatchOpen');page.click('#igBatchRun');page.click('#igBatchStop');page.wait_for_function("!document.getElementById('igBatchClose').disabled");assert page.evaluate('window.calls===4 && JSON.stringify(project)===window.before');assert 'Остановлено' in page.locator('#igBatchStatus').inner_text();page.click('#igBatchClose');assert not errors,errors;b.close();print('PASS: batch preview, partial failure, protected slides, PPTX, undo, stop; simulated model')
