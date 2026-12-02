"""Public editor: compact navigation, visible slides and preserved actions."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':900})
    errors=[]
    p.on('pageerror',lambda error:errors.append(str(error)))
    p.set_content(editor_html())
    p.evaluate("""()=>{
      project=validate({theme:themes[0],slides:Array.from({length:21},(_,i)=>({...blank(),heading:'Слайд '+(i+1),body:'Тезис '+(i+1)}))});
      selected=0;changed();
      window.originalDeck=JSON.stringify(project);
      window.originalControls=Object.fromEntries(['layout','heading','body','source','kicker','size','imageFile','reviseTextOpen','batchRevisionOpen','elementOpacity','elementX','quickUpload','quickPhoto','imageGenOpen'].map(id=>[id,document.getElementById(id)]));
      simplifyPublicStudio();
    }""")
    assert p.locator('#generate').is_visible() and p.locator('#pptx').is_visible()
    assert p.locator('#fileMenu > summary').is_visible()
    assert p.locator('#save').is_hidden()
    p.click('#fileMenu > summary')
    assert all(p.locator('#'+id).is_visible() for id in ('new','library','import','save','downloadShow','pdf'))
    p.keyboard.press('Escape')
    assert p.locator('#save').is_hidden()
    p.click('#helpMenu > summary')
    assert p.locator('#runtimeOpen').is_visible()
    p.click('#helpMenu > summary')
    assert p.locator('.right').is_hidden()
    assert p.locator('.toolpanel').is_visible()
    assert p.locator('#focusStudio').get_attribute('aria-pressed')=='false'
    p.click('#toggleProps')
    assert p.locator('.right').is_visible()
    assert p.evaluate("Object.entries(originalControls).every(([id,node])=>node&&document.getElementById(id)===node)")
    assert p.locator('#heading').is_visible() and p.locator('#body').is_visible()
    assert p.locator('#studioAiEdit').is_visible()
    assert p.locator('#source').is_hidden() and p.locator('#imageFile').is_hidden()
    p.click('#slideMetadataDetails > summary')
    assert p.locator('#source').is_visible() and p.locator('#kicker').is_visible()
    p.click('#slideMetadataDetails > summary')
    p.click('#slideIllustrationDetails > summary')
    assert p.locator('#size').is_visible() and p.locator('#imageFile').is_visible()
    p.click('#slideIllustrationDetails > summary')
    p.click('#closeProps')
    assert p.locator('.right').is_hidden()
    assert p.locator('#customDesignDetails').is_visible()
    assert p.locator('#bg').is_hidden()
    p.click('#customDesignDetails > summary')
    assert p.locator('#bg').is_visible()
    p.click('#customDesignDetails > summary')
    # The thumbnail itself, not just its containing list, must be on screen.
    for width,height in [(1440,900),(1280,720),(1920,1080)]:
        p.set_viewport_size({'width':width,'height':height})
        p.wait_for_function("""()=>{
          const list=document.getElementById('thumbs'),first=list.querySelector('.thumb'),last=list.querySelector('.thumb:last-child');
          if(!first)return false;
          const a=first.getBoundingClientRect(),b=list.getBoundingClientRect(),c=document.querySelector('.canvasScroll').getBoundingClientRect();
          return a.width>80&&a.height>60&&a.top>=b.top-1&&a.bottom<=b.bottom+1&&a.bottom<=innerHeight+1&&c.height>100&&list.scrollWidth>list.clientWidth;
        }""")
    p.locator('#thumbs .thumb').nth(1).click()
    assert p.evaluate('selected')==1
    assert p.evaluate('JSON.stringify(project)===originalDeck')
    p.fill('#slideSearch','Слайд 21')
    assert p.locator('#thumbs .thumb:visible').count()==1
    p.locator('#thumbs .thumb:visible').click()
    assert p.evaluate('selected')==20
    p.click('#clearSlideSearch')
    p.click('#slideBatchPanel > summary')
    assert p.locator('#batchSelectVisible').is_visible()
    p.click('#slideBatchPanel > summary')
    p.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),layout:'free',elements:[{kind:'text',x:10,y:15,w:60,h:20,text:'Редактируемый текст',font:24}]}]});
      selected=0;changed();
    }""")
    p.click('#toggleProps')
    assert p.locator('#objectEffectsDetails > summary').is_visible()
    assert p.locator('#elementOpacity').is_hidden()
    p.click('#objectEffectsDetails > summary')
    assert p.locator('#elementOpacity').is_visible()
    p.click('#objectEffectsDetails > summary')
    assert p.locator('#elementX').is_visible()
    assert p.locator('#objectArrangeDetails > summary').is_visible()
    assert p.locator('#selectAllObjects').is_hidden()
    p.click('#objectArrangeDetails > summary')
    assert p.locator('#selectAllObjects').is_visible()
    p.click('#closeProps')
    p.set_viewport_size({'width':390,'height':850})
    assert p.locator('#mobileCanvas').is_visible()
    assert p.locator('#mobileSlides').is_visible()
    p.click('#mobileProps')
    assert p.locator('.right').is_visible()
    assert p.locator('#editorCanvas').is_hidden()
    p.click('#mobileCanvas')
    assert p.locator('#editorCanvas').is_visible()
    assert p.locator('.right').is_hidden()
    p.click('#mobileSlides')
    p.locator('#thumbs .thumb').first.click()
    assert p.locator('#editorCanvas').is_visible()
    assert p.locator('#editorSlides').is_hidden()
    assert not errors,errors
    browser.close()
    print('PASS: public editor controls, desktop filmstrip, slide search and mobile navigation')
