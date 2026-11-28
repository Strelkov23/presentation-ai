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
    assert not errors,errors
    browser.close()
    print('PASS: 100-slide thumbnail reuse, navigation, reorder, and empty search')
