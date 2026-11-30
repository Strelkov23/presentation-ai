"""Imported layout ranking and near-duplicate composition avoidance."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    checks=p.evaluate("""()=>{
      const api=window.PresentationTemplateGeometry;
      const theme=validTheme(themes[0]);
      const source={...blank(),heading:'Анализ производства',
        body:'Проверяем исходные данные производства за отчётный период.\\nСопоставляем результаты и объясняем отклонения.',notes:'Исходные заметки',theme};
      const box=(x,y,w,h,font,limit=500)=>({x,y,w,h,font,limit,bold:false,align:'left'});
      const heading=box(6,12,88,16,36,180);
      const narrow={label:'narrow',heading,body:[box(6,34,16,6,24),box(50,34,16,6,24)]};
      const wide={label:'wide',heading,body:[box(6,34,43,45,24),box(51,34,43,45,24)]};
      const bad={...wide,label:'invalid',heading:{...heading,limit:4}};
      const ordered=api.rankImportedLayouts(source,theme,[narrow,bad,wide]);
      const options=api.candidates(source,theme,[narrow,bad,wide],0);
      const make=x=>({layout:'free',elements:[{kind:'text',text:'Тезис',x,y:10,w:30,h:20}]});
      const a={slide:make(10)},b={slide:make(15)},c={slide:make(45)};
      const key=JSON.stringify(['free',[10,10,30,20]]),usage=new Map([[key,1]]);
      return {
        readableFirst:ordered[0]?.label==='wide',
        invalidRejected:!ordered.includes(bad),
        stableOrder:api.rankImportedLayouts(source,theme,[wide,{...wide,label:'second'}])[0]===wide,
        hydrated:options[0]?.label==='wide'&&options[0].next.body===source.body&&
          options[0].next.heading===source.heading&&options[0].next.notes===source.notes,
        similar:similarSilhouette(key,JSON.stringify(['free',[15,10,30,20]])),
        distinct:!similarSilhouette(key,JSON.stringify(['free',[45,10,30,20]])),
        varied:chooseRhythmicVisual([b,c],usage,[key],'varied')===c,
        calm:chooseRhythmicVisual([b,c],usage,[key],'calm')===b,
        fallback:chooseRhythmicVisual([b],usage,[key],'balanced')===b
      };
    }""")
    assert all(checks.values()),checks
    browser.close()
    print('PASS: layout ranking, preserved content and near-duplicate geometry avoidance')
