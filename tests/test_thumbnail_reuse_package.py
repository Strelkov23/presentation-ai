from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(editor_html())
    result=page.evaluate("""() => {
      project=validate({theme:themes[0],slides:Array.from({length:100},(_,i)=>({...blank(),heading:'Слайд '+(i+1),body:'Тезис '+(i+1)}))});
      selected=0;changed();
      const root=document.getElementById('thumbs'),before=[...root.querySelectorAll('.mini .slide')];
      selected=49;refresh();
      const navigation=[...root.querySelectorAll('.mini .slide')].every((n,i)=>n===before[i]);
      slide().body='Обновлённый тезис';changed();
      const after=[...root.querySelectorAll('.mini .slide')],edited=after.filter((n,i)=>n!==before[i]).length;
      const moved=project.slides.pop();project.slides.unshift(moved);selected=0;changed();
      const reordered=[...root.querySelectorAll('.mini .slide')];
      return {navigation,edited,move:reordered[0]===after[99]&&reordered[1]===after[0],
        numbering:reordered[0].querySelector('.foot span:last-child').textContent==='01',
        readOnly:!root.querySelector('[data-element]'),count:reordered.length};
    }""")
    assert result=={'navigation':True,'edited':1,'move':True,'numbering':True,'readOnly':True,'count':100},result
    page.fill('#slideSearch','Несуществующий запрос')
    assert page.locator('#slideSearchEmpty').is_visible()
    page.evaluate("()=>{slide().notes='Новая заметка';changed()}")
    assert page.locator('#slideSearchEmpty').is_visible()
    page.fill('#slideSearch','')
    assert page.locator('#thumbs .thumb').count()==100
    # Measure work, not wall-clock timing: a keystroke must not scan 100 previews.
    work=page.evaluate("""()=>{
      const key=thumbnailVisualKey,filter=filterSlideList;
      let scans=0,searches=0;
      thumbnailVisualKey=(...args)=>{scans++;return key(...args)};
      filterSlideList=(...args)=>{searches++;return filter(...args)};
      try{
        const before=[...document.querySelectorAll('#thumbs .mini .slide')];
        const input=document.getElementById('body');
        input.value='Новый текст текущего слайда';
        input.dispatchEvent(new Event('input',{bubbles:true}));
        const after=[...document.querySelectorAll('#thumbs .mini .slide')];
        const direct={scans,searches,changed:after.filter((n,i)=>n!==before[i]).length};
        document.getElementById('slideSearch').value='Новый текст';
        scans=searches=0;
        input.value='Ещё один тезис';
        input.dispatchEvent(new Event('input',{bubbles:true}));
        const filtered={scans,searches,noMatches:!!document.getElementById('slideSearchEmpty')};
        document.getElementById('slideSearch').value='';
        filterSlideList();
        return {direct,filtered};
      }finally{thumbnailVisualKey=key;filterSlideList=filter}
    }""")
    assert work=={'direct':{'scans':1,'searches':0,'changed':1},'filtered':{'scans':1,'searches':1,'noMatches':True}},work
    assert not errors,errors
    browser.close()
    print('PASS: 100-slide thumbnail reuse, navigation, reorder, and empty search')
