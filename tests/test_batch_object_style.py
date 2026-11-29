"""Mixed-group property editing, preview, protected targets and undo."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),layout:'free',elements:[
        {kind:'rect',x:5,y:5,w:42,h:40,color:'#334455',opacity:90,group:'card'},
        {kind:'text',x:10,y:12,w:32,h:20,text:'Содержание',font:24,color:'#ffffff',bold:true,group:'card'},
        {kind:'text',x:60,y:15,w:30,h:30,text:'Другой объект',font:22,color:'#555555',locked:true}
      ]}]});selected=0;changed();
      window.before=JSON.stringify(project);window.objects=JSON.parse(JSON.stringify(slide().elements));
      document.getElementById('selectAllObjects').click();document.getElementById('batchObjectStyle').click();
    }""")
    assert page.locator('#batchStyleDialog').evaluate('(d)=>d.open')
    assert set(page.locator('#batchStyleProperty option').evaluate_all('(a)=>a.map(o=>o.value)'))=={'color','opacity'}
    page.select_option('#batchStyleProperty','opacity')
    page.fill('#batchStyleValue','101')
    page.click('#batchStylePreview')
    assert 'Недопустимое' in page.locator('#batchStyleStatus').inner_text()
    page.fill('#batchStyleValue','75')
    page.click('#batchStylePreview')
    assert page.locator('#objectStyleDialog').evaluate('(d)=>d.open')
    assert page.evaluate('JSON.stringify(project)===before')
    page.on('dialog',lambda d:d.accept())
    page.click('#objectStyleApply')
    assert page.evaluate("""()=>{
      return slide().elements.every((o,i)=>JSON.stringify(o)===JSON.stringify(i<2?{...objects[i],opacity:75}:objects[i]));
    }""")
    page.click('#undo')
    assert page.evaluate('JSON.stringify(project)===before')
    assert page.evaluate("""()=>{
      const a=slide().elements;
      return batchStyleCandidate(a,[0],'opacity',50)===null
        &&batchStyleCandidate(a,[0,1],'font',30)===null
        &&batchStyleCandidate(a,[2],'color','#ffffff')===null
        &&batchStyleCandidate(a,[0,1],'color','#bad')===null
        &&batchStyleCandidate(a,[0,1],'opacity',0.5)===null
        &&batchStyleCandidate(a,[0,1],'color','#123456').every((o,i)=>o.color===(i<2?'#123456':a[i].color));
    }""")
    browser.close()
    print('PASS: selected property only, mixed group, preview, invalid input and undo')
