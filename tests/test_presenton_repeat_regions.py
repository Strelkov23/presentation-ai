"""Repeatable Presenton fields: certified contraction, no invented geometry."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    checks=p.evaluate("""()=>{
      const api=window.PresentationTemplateGeometry;
      const slot=(name,x,y,w,h,size)=>({type:'text',decorative:false,name,position:{x,y},
        size:{width:w,height:h},font:{size},min_length:1,max_length:80});
      const row=i=>({type:'group',name:'item_'+i,size:{width:350,height:100},
        children:[slot('body_text',0,0,350,100,24)]});
      const grid={type:'grid',name:'items',position:{x:80,y:200},size:{width:1100,height:300},
        columns:3,rows:1,gap:20,min_children:2,max_children:3,children:[row(1),row(2),row(3)]};
      const make=g=>({layouts:[{id:'sample',components:[{elements:[slot('headline_text',80,60,1100,100,40),g]}]}]});
      const data=make(grid),before=JSON.stringify(data),layouts=api.extract(data),t=layouts[1];
      const theme=validTheme(themes[0]),source={...blank(),heading:'Ключевые направления',
        body:'Анализ данных\\nПроверка результатов',notes:'Исходные заметки',theme};
      const options=api.candidates(source,theme,layouts,0);
      return {
        contraction:layouts.length===2&&layouts[0].body.length===3&&t.body.length===2&&t.repeatCount===2,
        unchanged:JSON.stringify(data)===before,
        minimum:api.extract(make({...grid,min_children:3})).length===1,
        heterogeneous:api.extract(make({...grid,children:[row(1),row(2),{...row(3),name:'unrelated'}]})).length===1,
        noExpansion:api.extract(make({...grid,max_children:6})).every(l=>l.body.length<=3),
        hydrated:options.length===1&&options[0].next.body===source.body&&
          options[0].next.notes===source.notes&&options[0].next.elements.some(o=>o.text==='Анализ данных')&&
          options[0].next.elements.some(o=>o.text==='Проверка результатов')
      };
    }""")
    assert all(checks.values()),checks
    browser.close()
    print('PASS: certified repeat contraction, original geometry, exact content and no expansion')
