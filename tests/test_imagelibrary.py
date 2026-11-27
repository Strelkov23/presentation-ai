from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
from PIL import Image
import io,base64,re,os
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+ (root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
def png(color):
 f=io.BytesIO();Image.new('RGBA',(240,120),color).save(f,format='PNG');return f.getvalue()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
 mock=os.getenv('PRESENTATION_MOCK_IDB')=='1'
 if mock:
  # Explicit test double for storage only; this environment blocks navigations to localhost.
  bridge="""let fakeRows=new Map();const copy=x=>JSON.parse(JSON.stringify(x));const fakeDB={createObjectStore(){},transaction(){const t={aborted:false,abort(){this.aborted=true;setTimeout(()=>this.onabort?.(),0)},objectStore(){return {getAll(){const r={};setTimeout(()=>{if(t.aborted)return;r.result=copy([...fakeRows.values()]);r.onsuccess?.();setTimeout(()=>{if(!t.aborted)t.oncomplete?.()},0)},0);return r},add(a){fakeRows.set(a.id,copy(a));return {}},delete(id){fakeRows.delete(id);setTimeout(()=>{if(!t.aborted)t.oncomplete?.()},0);return {}}}}};return t}};Object.defineProperty(window,'indexedDB',{value:{open(){const r={result:fakeDB};setTimeout(()=>r.onsuccess?.(),0);return r}}});"""
  page.set_content(html.replace('<script>', '<script>'+bridge+'</script><script>',1))
 else:
  page.route('http://localhost:8765/**',lambda r:r.fulfill(status=200,content_type='text/html',body=html));page.goto('http://localhost:8765/')
 page.evaluate('''()=>{project=validate({theme:themes[1],slides:[{...blank(),heading:'Промышленное оборудование',body:'Завод и выпуск продукции',source:'Статья, с. 15',notes:'Доклад'},{...blank(),heading:'Космос',body:'Орбита спутника'},{...blank(),heading:'Лес',body:'Деревья',theme:themes[0]},{...blank(),layout:'chart',heading:'Завод',body:'2024 | 20'}]});selected=0;changed();window.before=JSON.stringify(project)}''')
 page.click('[data-tool=upload]');page.click('#imageLibraryOpen');page.wait_for_function("document.getElementById('imageLibraryStatus').textContent.includes('только')")
 def add(name,tags,color):
  page.locator('#imageLibraryFile').set_input_files({'name':name+'.png','mimeType':'image/png','buffer':png(color)});page.fill('#imageLibraryName',name);page.fill('#imageLibraryTags',tags);page.fill('#imageLibraryCredit','Собственное изображение');page.click('#imageLibraryAdd');page.wait_for_function("!document.getElementById('imageLibraryAdd').disabled")
 add('Завод','промышленность оборудование завод',(40,50,60,150));assert page.locator('#imageLibraryList .imageAsset').count()==1,page.locator('#imageLibraryStatus').inner_text()
 add('Завод повтор','завод',(40,50,60,150));assert 'уже есть' in page.locator('#imageLibraryStatus').inner_text()
 add('Лес','деревья лес',(20,120,40,255));assert page.locator('#imageLibraryList .imageAsset').count()==2
 page.fill('#imageLibrarySearch','оборудование');assert page.locator('#imageLibraryList .imageAsset').count()==1
 page.fill('#imageLibrarySearch','галактика');assert page.locator('#imageLibraryList .imageAsset').count()==0
 page.fill('#imageLibrarySearch','');page.click('#imageLibrarySuggest');assert page.locator('#imageLibrarySuggestions .slide').count()==1,page.locator('#imageLibraryStatus').inner_text();assert page.evaluate('JSON.stringify(project)===window.before');page.click('#imageLibraryApply')
 assert page.evaluate('slide().layout==="image" && slide().imageAlt.includes("Собственное") && slide().source==="Статья, с. 15" && slide().notes==="Доклад"');assert page.evaluate('project.slides[1].layout==="body" && project.slides[2].layout==="body" && project.slides[3].layout==="chart"')
 raw=page.evaluate("async()=>await makePptx().write({outputType:'base64'})");r=Presentation(io.BytesIO(base64.b64decode(raw)));assert len(r.slides)==4;assert any(sh.shape_type==13 for sh in r.slides[0].shapes);assert "Собственное изображение" in r.slides[0]._element.xml
 page.click('#undo');assert page.evaluate('JSON.stringify(project)===window.before');page.click('#redo');assert page.evaluate('slide().layout==="image"');
 if not mock:page.reload();assert page.evaluate('slide().layout==="image"');
 page.click('[data-tool=upload]');page.click('#imageLibraryOpen');page.wait_for_function("document.querySelectorAll('#imageLibraryList .imageAsset').length===2");page.fill('#imageLibrarySearch','завод');page.locator('#imageLibraryList button').last.click();page.wait_for_function("document.getElementById('imageLibraryStatus').textContent.includes('удалено')");assert page.evaluate('Boolean(slide().image)');assert not errors,errors
 print('PASS: offline image storage, duplicate check, search, preview, protected slides, provenance, undo/redo, deletion and PPTX; real reload tested only without mock');b.close()
