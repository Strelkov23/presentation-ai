from playwright.sync_api import sync_playwright
from browser_harness import editor_html
from PIL import Image
from io import BytesIO
import base64

buf=BytesIO()
Image.new('RGB',(480,320),'#486f8a').save(buf,format='JPEG')
image='data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.on('dialog',lambda dialog:dialog.accept())
    page.set_content(editor_html())
    result=page.evaluate("""img => {
      const body='Объяснение темы с дополнительными подробностями. '.repeat(11);
      project=validate({theme:themes[0],slides:[
        {...blank(),heading:'Содержательный слайд',body,source:'Учебный материал',kicker:'Раздел',notes:'Доклад'},
        {...blank(),layout:'image',heading:'Иллюстрация',body:'Подпись к изображению',image:img,imageAlt:'Тестовое изображение',source:'Архив'}
      ]});
      selected=0;changed();
      const original=JSON.stringify(project),choose=layout=>{const el=document.getElementById('layout');el.value=layout;el.dispatchEvent(new Event('change'))};
      choose('free');
      const s=slide(),parts=s.elements.filter(o=>o.kind==='text'&&![s.heading,s.kicker,s.source].includes(o.text));
      const converted=s.layout==='free'&&parts.map(o=>o.text).join('')===body&&parts.every(o=>o.text.length<=500)&&s.elements.some(o=>o.text===s.source)&&s.notes==='Доклад';
      const last=s.elements.indexOf(parts.at(-1)),target=revisionTarget(s,null,last),updated=revisedSlide(s,target,'Уточнение');
      const synchronized=updated?.body===body.slice(0,body.length-parts.at(-1).text.length)+'Уточнение';
      const freeOriginal=JSON.stringify(s);
      choose('body');
      const copied=project.slides.length===3&&JSON.stringify(project.slides[0])===freeOriginal&&slide().layout==='body'&&slide().body===body;
      selected=2;refresh();choose('free');
      const photo=slide().elements.find(o=>o.kind==='photo');
      return {converted,synchronized,copied,photo:photo?.image===img&&photo?.alt==='Тестовое изображение',source:slide().elements.some(o=>o.text==='Архив')};
    }""",image)
    assert all(result.values()),result
    browser.close()
    print('PASS: full-body free conversion, metadata edits, original preservation and photograph')
