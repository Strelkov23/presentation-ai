from playwright.sync_api import sync_playwright
from browser_harness import editor_html
from PIL import Image
from io import BytesIO
import base64

buf=BytesIO()
Image.new('RGB',(768,512),'#3a8b99').save(buf,format='JPEG')
image='data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    result=page.evaluate("""img => {
      const t=themes[0],s={...blank(),layout:'image',heading:'Природная среда',body:'Леса и реки',notes:'Доклад',source:'Учебный материал',image:img,imageAlt:'Тестовая иллюстрация'};
      const before=JSON.stringify(s),opts=creationImageAlternatives(s,t,1);
      const positions=[1,3,5,7,9].map(i=>({i}));
      const shapes=['Короткий текст','x'.repeat(150),'x'.repeat(200)].map(body=>creationImageShape({...s,body},'auto'));
      const dir=creationImageArtDirection(s,t,'auto','research','auto');
      const match=creationLibraryRank({...s,heading:'Природа леса',body:'Лесные растения'},[
        {id:'1',name:'Природа леса',tags:'природа леса лесные растения'},
        {id:'2',name:'Леса',tags:'природа леса'}
      ]);
      return {count:opts.length,preserved:opts.every(o=>creationImageContentPreserved(s,o.slide)),
        unchanged:JSON.stringify(s)===before,shapes,order:creationImageOrder(positions,3,'spread').slice(0,3).map(e=>e.i),
        center:creationImageOrder(positions,1,'spread')[0].i,
        style:dir.style,prompt:dir.prompt,rankedFallback:!!match.choice&&match.alternatives.length===1};
    }""",image)
    assert result['count']>=2 and result['preserved'] and result['unchanged'],result
    assert result['shapes']==['landscape','square','portrait'] and result['order']==[1,9,5] and result['center']==5
    assert result['style']=='technical' and len(result['prompt'])<=800 and 'not documentary evidence' in result['prompt']
    assert result['rankedFallback'],result
    browser.close()
    print('PASS: image aspect, distribution, safe composition and ranked fallback')
