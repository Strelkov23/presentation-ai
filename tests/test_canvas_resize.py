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
    assert p.locator('#stage .groupSideResizeGrip').count()==4
    sides=p.evaluate("""()=>{
      const a=slide().elements,before=JSON.stringify(a),close=(x,y)=>Math.abs(x-y)<1e-7;
      const east=resizeSideGeometry(a,'e',10,99),west=resizeSideGeometry(a,'w',-10,99),
        south=resizeSideGeometry(a,'s',99,10),north=resizeSideGeometry(a,'n',99,-10);
      return {
        east:close(east[0].x,10)&&close(east[0].w,25)&&close(east[1].x,47.5)&&east[0].h===10,
        west:close(west[0].x,0)&&close(west[1].x+west[1].w,50)&&west[0].y===15,
        south:close(south[0].y,15)&&close(south[0].h,15)&&south[0].w===20,
        north:close(north[0].y,5)&&close(north[1].y+north[1].h,35),
        floor:resizeSideGeometry(a,'e',-1000,0)[0].w>=5-1e-8,
        bounds:close(resizeSideGeometry(a,'w',-1000,0)[0].x,0),
        locked:resizeSideGeometry([{...a[0],locked:true},a[1]],'e',10,0)===null,
        unchanged:JSON.stringify(a)===before
      };
    }""")
    assert all(sides.values()),sides
    def grip_center(selector):
        # Wait for the actual handle to be stable and hit-testable before
        # taking coordinates. The canvas fits its viewport asynchronously.
        locator=p.locator(selector)
        locator.hover()
        box=locator.bounding_box()
        assert box
        x,y=box['x']+box['width']/2,box['y']+box['height']/2
        assert locator.evaluate('(el,pt)=>el.contains(document.elementFromPoint(pt.x,pt.y))',{'x':x,'y':y}),selector
        return x,y
    def begin_drag():
        x,y=grip_center('#stage .groupResizeGrip[data-corner=se]')
        art=p.locator('#stage .slide').bounding_box()
        assert art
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
    # Undo restores the deck, not transient multi-selection.
    p.evaluate("document.getElementById('selectAllObjects').click()")
    assert p.locator('#stage .groupSideResizeGrip').count()==4
    x,y=grip_center('#stage .groupSideResizeGrip[data-side=e]')
    art=p.locator('#stage .slide').bounding_box()
    assert art
    p.mouse.move(x,y);p.mouse.down()
    p.mouse.move(x+art['width']*.1,y+art['height']*.03,steps=6)
    assert p.evaluate('JSON.stringify(project)===originalDeck')
    p.mouse.up()
    assert p.evaluate("""()=>{const [a,b]=slide().elements;return Math.abs(a.w-25)<.2&&a.h===10&&a.x===10&&b.y===25&&a.font===24}""")
    p.click('#undo')
    assert p.evaluate('JSON.stringify(project)===originalDeck')
    p.evaluate("window.studioLayerPick(0)")
    assert p.locator('#stage .groupResizeGrip').count()==0
    assert p.locator('#stage .resizeGrip').count()==1
    x,y=grip_center('#stage .resizeGrip')
    art=p.locator('#stage .slide').bounding_box()
    assert art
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
