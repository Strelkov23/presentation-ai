"""Canvas movement: transactional drag, group spacing, axis lock and snap."""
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
        {kind:'rect',x:10.123,y:10,w:20,h:10,group:'test'},
        {kind:'rect',x:40.456,y:20,w:10,h:10,group:'test'},
        {kind:'rect',x:70,y:60,w:10,h:10,locked:true}
      ])}]});selected=0;changed();
      simplifyPublicStudio();
      window.originalDeck=JSON.stringify(project);
      window.studioLayerPick(0);
    }""")
    checks=p.evaluate("""()=>{
      const a=[{x:10.123,y:10,w:20,h:10},{x:40.456,y:20,w:10,h:10}],b=JSON.stringify(a);
      const eq=(x,y)=>Math.abs(x-y)<1e-8;
      const axis=dragGeometry(a,[],100,80,1000,500,{snap:false,axis:'x'}),
        vertical=dragGeometry(a,[],100,80,1000,500,{snap:false,axis:'y'}),
        limit=dragGeometry(a,[],10000,-10000,1000,500,{snap:false}),
        one=[{x:10,y:15,w:20,h:10}],obstacle=[{x:40,y:70,w:10,h:10}],
        snap=dragGeometry(one,obstacle,96,0,1000,500,{snap:true,axis:'x'}),
        hidden=dragGeometry(one,[{...obstacle[0],hidden:true}],96,0,1000,500,{snap:true,axis:'x'}),
        opacity=dragGeometry(one,[{...obstacle[0],opacity:0}],96,0,1000,500,{snap:true,axis:'x'});
      return eq(axis.dx,10)&&axis.dy===0&&vertical.dx===0&&eq(vertical.dy,16)&&
        eq(axis.positions[1].x-axis.positions[0].x,a[1].x-a[0].x)&&
        eq(limit.positions[1].x+10,100)&&eq(limit.positions[0].y,0)&&
        eq(snap.dx,10)&&snap.guides.some(([d,v])=>d==='x'&&v===40)&&
        eq(hidden.dx,9.6)&&eq(opacity.dx,9.6)&&
        dragGeometry([{...one[0],locked:true}],[],20,20,1000,500)===null&&JSON.stringify(a)===b;
    }""")
    assert checks
    guides=p.evaluate("""()=>{
      const one=[{x:10,y:15,w:20,h:10}],eq=(x,y)=>Math.abs(x-y)<1e-8;
      const center=dragGeometry(one,[{x:35,y:40,w:10,h:10}],196,0,1000,500,{axis:'x'});
      const edge=dragGeometry(one,[{x:40,y:40,w:10,h:10}],96,0,1000,500,{axis:'x'});
      const stage=dragGeometry(one,[],296,0,1000,500,{axis:'x'});
      const invalid=dragGeometry(one,[{x:40,y:40,w:0,h:10}],96,0,1000,500,{axis:'x'});
      return {center:eq(center.dx,20)&&center.guides[0][1]===40,
        local:eq(edge.dx,10)&&edge.guides[0][2]>0&&edge.guides[0][3]<100,
        stage:eq(stage.dx,30)&&stage.guides[0][2]===0&&stage.guides[0][3]===100,
        invalid:eq(invalid.dx,9.6),axis:edge.guides.every(g=>g[0]==='x'),
        unsnapped:dragGeometry(one,[],296,0,1000,500,{snap:false}).guides.length===0};
    }""")
    assert all(guides.values()),guides
    assert p.locator('#stage .groupResizeFrame').count()==1
    def begin_drag():
        obj=p.locator('#stage [data-element="0"]').bounding_box()
        art=p.locator('#stage .slide').bounding_box()
        assert obj and art
        x,y=obj['x']+obj['width']/2,obj['y']+obj['height']/2
        p.mouse.move(x,y)
        p.mouse.down()
        p.keyboard.down('Alt')
        p.keyboard.down('Shift')
        p.mouse.move(x+art['width']*.1,y+art['height']*.04,steps=6)
    def end_drag():
        p.mouse.up()
        p.keyboard.up('Shift')
        p.keyboard.up('Alt')
    begin_drag()
    assert p.evaluate('JSON.stringify(project)===originalDeck')
    p.keyboard.press('Escape')
    end_drag()
    assert p.evaluate('JSON.stringify(project)===originalDeck')
    begin_drag()
    assert p.evaluate('JSON.stringify(project)===originalDeck')
    end_drag()
    assert p.evaluate("""()=>{
      const [a,b,c]=slide().elements;
      return Math.abs(a.x-20.123)<.2&&a.y===10&&b.y===20&&
        Math.abs((b.x-a.x)-(40.456-10.123))<1e-8&&c.x===70&&c.locked;
    }""")
    p.click('#undo')
    assert p.evaluate('JSON.stringify(project)===originalDeck')
    assert p.locator('#stage .guide-line').count()==0
    assert not errors,errors
    browser.close()
    print('PASS: transactional group dragging, axis lock, snap, Escape and undo')
