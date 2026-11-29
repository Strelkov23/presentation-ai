"""Prevent exact duplicates across different names and free-slide photo objects."""
import base64,io
from PIL import Image
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
def bitmap(color):
    data=io.BytesIO()
    Image.new('RGB',(480,320),color).save(data,format='JPEG')
    return 'data:image/jpeg;base64,'+base64.b64encode(data.getvalue()).decode()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.click('#generate')
    page.select_option('#creationImages','library')
    page.select_option('#creationImageCount','2')
    page.select_option('#creationImageDistribution','sequential')
    result=page.evaluate(r"""imgs=>{
      const deck=validate({theme:themes[0],slides:[
        {...blank(),layout:'free',heading:'Обложка',elements:[{kind:'photo',x:10,y:15,w:60,h:60,image:imgs[0],alt:'Старое фото'}]},
        {...blank(),heading:'Промышленное оборудование',body:'Завод и станки.'},
        {...blank(),heading:'Промышленное производство',body:'Оборудование завода.'}
      ]});
      const assets=[
        {id:'old',name:'Копия обложки',tags:'промышленное оборудование завод станки производство',credit:'Архив',data:imgs[0]},
        {id:'a',name:'Первый файл',tags:'промышленное оборудование завод станки производство',credit:'Архив А',data:imgs[1]},
        {id:'b',name:'Второй файл',tags:'промышленное оборудование завод станки производство',credit:'Архив Б',data:imgs[1]}
      ];
      const existing=creationExistingImageIndex(deck),rows=[
        {i:1,check:{checked:true},assetId:'a',next:{layout:'image',image:imgs[1]}},
        {i:2,check:{checked:true},assetId:'b',next:{layout:'free',elements:[{kind:'photo',image:imgs[1]}]}}
      ];
      const pairs=creationImageConflicts(rows,existing);
      const old=creationImageConflicts([{i:1,check:{checked:true},assetId:'different',next:{layout:'image',image:imgs[0]}}],existing);
      window.creationLibraryAssets=async()=>assets;
      window.sample=deck;window.before=JSON.stringify(project);window.pending=reviewCreationImages(sample);
      return {pairs,old,existing:existing.size};
    }""",[bitmap('red'),bitmap('blue')])
    assert result=={'pairs':[[2,3]],'old':[[1,2]],'existing':1},result
    page.wait_for_function("!document.getElementById('creationImageSkip').disabled")
    rows=page.locator('#creationImageList [data-slide-index]')
    assert rows.count()>=1
    assert 'Копия обложки' not in rows.first.inner_text()
    if rows.count()==2:
        for i in range(2):
            rows.nth(i).locator('input').check()
        assert page.locator('#creationImageAccept').is_disabled()
        rows.nth(1).locator('input').uncheck()
    else:
        rows.first.locator('input').check()
    assert page.evaluate('JSON.stringify(project)===before')
    page.click('#creationImageAccept')
    assert page.evaluate("""async()=>{
      const r=await pending,index=creationExistingImageIndex(r.deck);
      return index.size===2&&JSON.stringify(r.deck.slides[0])===JSON.stringify(sample.slides[0]);
    }""")
    browser.close()
    print('PASS: exact duplicate protection across aliases, layouts, existing deck and manual selection')
