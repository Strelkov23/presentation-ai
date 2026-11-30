"""Thumbnail-only deferred image loading and invisible metadata reuse."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(editor_html())
    result=page.evaluate(r"""()=>{
      const img=document.createElement('canvas').toDataURL('image/png');
      const s={...blank(),layout:'free',heading:'Исходный заголовок',body:'Тезис',elements:validElements([{kind:'photo',image:img,x:10,y:15,w:40,h:30}])};
      project=validate({theme:themes[0],slides:[s,{...blank(),layout:'image',image:img,heading:'Фотография'}]});selected=0;changed();
      const p=slide(),root=$('thumbs'),before=root.querySelector('.mini .slide'),image=before.querySelector('img'),main=$('stage').querySelector('img');
      const deferred=image.loading==='lazy'&&image.decoding==='async'&&root.querySelector('[data-slide-index="1"] img').loading==='lazy';
      const stageImmediate=main.loading!=='lazy'&&main.getAttribute('src')===img&&renderSlide(p,-1).querySelector('img').loading!=='lazy';
      p.heading='Новый заголовок';p.body='Новый тезис';p.source='Источник';changed();
      const reuse=root.querySelector('.mini .slide')===before&&root.querySelector('[data-slide-index="0"] small').textContent.includes('Новый заголовок');
      p.elements[0].x=20;changed();
      const updated=root.querySelector('.mini .slide')!==before&&root.querySelector('.mini .freeobj').style.left==='20%';
      return {deferred,stageImmediate,reuse,updated};
    }""")
    assert all(result.values()),result
    assert not errors,errors
    browser.close()
    print('PASS: thumbnail-only lazy image loading, metadata reuse and geometry invalidation')
