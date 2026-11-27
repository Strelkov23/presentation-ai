from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
import io,base64,re,json
root=Path(__file__).resolve().parents[1]
def inline(m):
 js=(root/m[1]).read_text()
 if m[1]=='diagrams.js':js=js.replace("location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname)",'true')
 return '<script>'+js.replace('</script','<\\/script')+'</script>'
html=re.sub(r'<script src="([^\"]+)"></script>',inline,(root/'index.html').read_text())
rows=[{'from':'Предприятие','to':'данные','label':'передаёт','quote':'Предприятие передаёт данные.'},{'from':'Регулятор','to':'план','label':'утверждает','quote':'Регулятор утверждает план.'}]
bridge='''window.invalid=false;window.fetch=async(path)=>({ok:true,json:async()=>path==='/api/models'?{models:['demo']}:{relations:window.invalid?[{...ROWS[0],quote:'Неверная цитата'}]:ROWS}});'''.replace('ROWS',json.dumps(rows,ensure_ascii=False))
html=html.replace('<script>', '<script>'+bridge+'</script><script>',1)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});page.set_default_timeout(6000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
 page.evaluate('''()=>{project=validate({theme:themes[1],slides:[{...blank(),heading:'Исследование',body:'Предприятие передаёт данные. Регулятор утверждает план.',source:'Статья, с. 15'}]});selected=0;changed();window.before=JSON.stringify(project)}''')
 page.click('[data-tool=elements]');page.click('#diagramOpen');page.click('#diagramLoad');page.wait_for_function("document.getElementById('diagramModel').value==='demo'");page.click('#diagramRun');page.wait_for_function("!document.getElementById('diagramApply').disabled");assert page.evaluate('JSON.stringify(project)===window.before');assert page.locator('#diagramPreview .slide').count()==1;page.click('#diagramApply');assert page.evaluate('project.slides.length===2 && project.slides[1].layout==="free" && project.slides[1].source==="Статья, с. 15" && project.slides[1].notes.includes("Предприятие передаёт данные.") && JSON.stringify(project.slides[0])===JSON.stringify(JSON.parse(window.before).slides[0])');raw=page.evaluate("async()=>await makePptx().write({outputType:'base64'})");p=Presentation(io.BytesIO(base64.b64decode(raw)));assert len(p.slides)==2;assert any(getattr(sh,'text','')=='Предприятие' for sh in p.slides[1].shapes);assert any(getattr(sh,'text','')=='Статья, с. 15' for sh in p.slides[1].shapes);page.click('#undo');assert page.evaluate('JSON.stringify(project)===window.before');page.click('#diagramOpen');page.evaluate('window.invalid=true');page.click('#diagramRun');page.wait_for_function("document.getElementById('diagramStatus').textContent.includes('не подтверждена')");assert page.locator('#diagramApply').is_disabled();assert not errors,errors;b.close();print('PASS: grounded preview, new slide, original unchanged, native PPTX, undo, rejected false quote; simulated model')
