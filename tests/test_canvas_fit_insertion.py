"""Verify viewport fitting and non-overlapping insertion on actual browser geometry."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':820})
    p.set_content(editor_html())
    p.evaluate('simplifyPublicStudio()')
    p.click('#fitZoom')
    p.wait_for_function("""()=>{
      const c=document.querySelector('.canvasScroll'),s=document.querySelector('#stage .slide');
      if(!s)return false;
      const a=c.getBoundingClientRect(),b=s.getBoundingClientRect();
      return b.left>=a.left-1&&b.right<=a.right+1&&b.top>=a.top-1&&b.bottom<=a.bottom+1;
    }""")
    p.set_viewport_size({'width':1280,'height':720})
    p.wait_for_function("""()=>{
      const c=document.querySelector('.canvasScroll'),s=document.querySelector('#stage .slide');
      return s.getBoundingClientRect().height<=c.clientHeight+1&&s.getBoundingClientRect().width<=c.clientWidth+1;
    }""")
    p.locator('#zoom').fill('140')
    assert p.locator('#zoomLabel').inner_text()=='140%'
    p.click('#fitZoom')
    assert p.locator('#fitZoom').get_attribute('aria-pressed')=='true'
    result=p.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),layout:'free',elements:[]}]});
      selected=0;changed();
      for(let i=0;i<5;i++)addElement('text');
      const items=slide().elements;
      const overlap=(a,b)=>Math.max(0,Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x))*Math.max(0,Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y));
      return {count:items.length,within:items.every(a=>a.x>=0&&a.y>=0&&a.x+a.w<=100.001&&a.y+a.h<=100.001),collisions:items.flatMap((a,i)=>items.slice(i+1).map(b=>overlap(a,b))).filter(v=>v>.01),positions:items.map(a=>[a.x,a.y])};
    }""")
    assert result['count']==5 and result['within'] and not result['collisions'],result
    browser.close()
    print('PASS: full slide viewport fit, resize, manual zoom and non-overlapping new text blocks')
