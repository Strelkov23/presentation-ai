"""Canvas resizing: group corners, preview-only gestures, cancellation and undo."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    p.on('pageerror',lambda error:errors.append(str(error)))
    p.set_content(editor_html())
    p.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),layout:'free',elements:validElements([
        {kind:'text',text:'Исходный текст',x:10,y:15,w:20,h:10,font:24},
        {kind:'rect',x:40,y:25,w:10,h:10}
      ])}]});selected=0;changed();
      simplifyPublicStudio();
      window.originalDeck=JSON.stringify(project);
      document.getElementById('selectAllObjects').click();
    }""")
    checks=p.evaluate("""()=>{
      const a=slide().elements,before=JSON.stringify(a),close=(x,y)=>Math.abs(x-y)<1e-7;
      const corners=['nw','ne','sw','se'].map(c=>{
        const east=c.endsWith('e'),south=c.startsWith('s');
        const next=resizeCornerGeometry(a,c,east?8:-8,south?4:-4);
        const b={l:Math.min(...next.map(o=>o.x)),r:Math.max(...next.map(o=>o.x+o.w)),
                 t:Math.min(...next.map(o=>o.y)),b:Math.max(...next.map(o=>o.y+o.h))};
        return close((b.r-b.l)/(b.b-b.t),2)&&close(next[0].w,24)&&
          close(east?b.l:b.r,east?10:50)&&close(south?b.t:b.b,south?15:35);
      });
      return corners.every(Boolean)&&JSON.stringify(a)===before&&
        resizeCornerGeometry([{...a[0],locked:true},a[1]],'se',10,10)===null&&
        resizeCornerGeometry(a,'se',-1000,-1000)[0].h>=5-1e-8;
    }""")
    assert checks
    assert p.locator('#stage .groupResizeGrip').count()==4
    def begin_drag():
        grip=p.locator('#stage .groupResizeGrip[data-corner=se]').bounding_box()
        art=p.locator('#stage .slide').bounding_box()
        assert grip and art
        x,y=grip['x']+grip['width']/2,grip['y']+grip['height']/2
        p.mouse.move(x,y)
        p.mouse.down()
        p.mouse.move(x+art['width']*.08,y+art['height']*.04,steps=6)
    begin_drag()
    assert p.evaluate('JSON.stringify(project)===originalDeck')
    p.keyboard.press('Escape')
    p.mouse.up()
    assert p.evaluate('JSON.stringify(project)===originalDeck')
    begin_drag()
    p.mouse.up()
    assert p.evaluate("""()=>{
      const [a,b]=slide().elements;
      return Math.abs(a.w-24)<.1&&Math.abs(a.h-12)<.1&&Math.abs(b.x-46)<.1&&a.font===24&&a.text==='Исходный текст';
    }""")
    p.click('#undo')
    assert p.evaluate('JSON.stringify(project)===originalDeck')
    p.evaluate("window.studioLayerPick(0)")
    assert p.locator('#stage .groupResizeGrip').count()==0
    assert p.locator('#stage .resizeGrip').count()==1
    grip=p.locator('#stage .resizeGrip').bounding_box()
    art=p.locator('#stage .slide').bounding_box()
    x,y=grip['x']+grip['width']/2,grip['y']+grip['height']/2
    p.mouse.move(x,y)
    p.mouse.down()
    p.keyboard.down('Shift')
    p.mouse.move(x+art['width']*.04,y+art['height']*.02,steps=6)
    assert p.evaluate('JSON.stringify(project)===originalDeck')
    p.mouse.up()
    p.keyboard.up('Shift')
    assert p.evaluate("Math.abs(slide().elements[0].w/slide().elements[0].h-2)<1e-6")
    assert p.evaluate('slide().elements[0].w>20')
    p.click('#undo')
    assert p.evaluate('JSON.stringify(project)===originalDeck')
    assert not errors,errors
    browser.close()
    print('PASS: group and single resizing, transactional preview, Escape and undo')
