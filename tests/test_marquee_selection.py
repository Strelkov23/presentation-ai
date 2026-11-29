"""Real Chromium: rectangle selection, grouping, locks, additive selection and undo."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),layout:'free',elements:[
        {kind:'rect',x:10,y:15,w:10,h:10,color:'#334455'},
        {kind:'rect',x:25,y:15,w:10,h:10,color:'#334455',group:'g-one'},
        {kind:'text',x:38,y:15,w:12,h:10,text:'Группа',group:'g-one'},
        {kind:'rect',x:55,y:15,w:10,h:10,color:'#334455',locked:true},
        {kind:'rect',x:70,y:15,w:10,h:10,color:'#334455',hidden:true},
        {kind:'rect',x:70,y:65,w:10,h:10,color:'#334455'}
      ]}]});selected=0;changed();window.original=JSON.stringify(project);
    }""")
    assert page.evaluate("marqueeSelection(slide().elements,{l:20,t:10,r:37,b:30})")==[]
    assert page.evaluate("marqueeSelection(slide().elements,{l:5,t:10,r:85,b:30})")==[0,1,2]
    art=page.locator('#stage .slide.free')
    art.scroll_into_view_if_needed()
    def drag(x1,y1,x2,y2,shift=False):
        art.scroll_into_view_if_needed()
        page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        box=art.bounding_box()
        assert page.evaluate('([x,y])=>document.elementFromPoint(x,y)===document.querySelector("#stage .slide.free")',[box['x']+box['width']*x1/100,box['y']+box['height']*y1/100]),box
        if shift: page.keyboard.down('Shift')
        page.mouse.move(box['x']+box['width']*x1/100,box['y']+box['height']*y1/100)
        page.mouse.down()
        page.mouse.move(box['x']+box['width']*x2/100,box['y']+box['height']*y2/100,steps=8)
        page.mouse.up()
        if shift: page.keyboard.up('Shift')
    drag(5,10,85,30)
    assert page.evaluate('studioLayerSelection()')==[0,1,2]
    assert page.locator('#stage .selection-marquee').count()==0
    drag(65,60,85,80,shift=True)
    assert page.evaluate('studioLayerSelection()')==[0,1,2,5],page.evaluate('studioLayerSelection()')
    assert page.evaluate('JSON.stringify(project)===original')
    drag(64,58,87,82)
    assert page.evaluate('studioLayerSelection()')==[5]
    page.keyboard.press('ArrowRight')
    assert page.evaluate('slide().elements[5].x===70.25')
    page.click('#undo')
    assert page.evaluate('JSON.stringify(project)===original')
    browser.close()
    print('PASS: rectangular selection, whole groups, lock/visibility safeguards, additive selection and undo')
