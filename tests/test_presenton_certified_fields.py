"""Presenton V2 certified text constraints, using original synthetic fields."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    checks=p.evaluate("""()=>{
      const api=window.PresentationTemplateGeometry;
      const slot=(name,x,y,w,h,size,min,max,vertical)=>({
        type:'text',decorative:false,name,position:{x,y},size:{width:w,height:h},
        font:{size,bold:false},min_length:min,max_length:max,alignment:{vertical}
      });
      const heading=slot('headline_text',80,70,1100,120,40,8,60,'top');
      const body=slot('body_text',80,240,1100,300,48,15,160,'bottom');
      const data={layouts:[{id:'sample',components:[{elements:[heading,body]}]}]};
      const extracted=api.extract(data),t=extracted[0];
      const theme=validTheme(themes[0]);
      const source={...blank(),heading:'Название исследования',body:'Проверяем исходный материал и сохраняем факты.',notes:'Заметки',theme};
      const next=api.candidates(source,theme,extracted,0)[0]?.next;
      return {
        explicit:t.heading.role==='heading'&&t.heading.font===30,
        limits:t.heading.minimum===8&&t.body[0].minimum===15,
        alignment:t.heading.verticalAlign==='top'&&t.body[0].verticalAlign==='bottom',
        bodyShort:api.candidates({...source,body:'Кратко'},theme,extracted,0).length===0,
        titleShort:api.candidates({...source,heading:'Тема'},theme,extracted,0).length===0,
        titleLong:api.candidates({...source,heading:'А'.repeat(61)},theme,extracted,0).length===0,
        preserved:!!next&&next.heading===source.heading&&next.body===source.body&&next.notes===source.notes,
        rendered:!!next&&next.elements.some(o=>o.text===source.heading&&o.verticalAlign==='top')&&
          next.elements.some(o=>o.text===source.body&&o.verticalAlign==='bottom')
      };
    }""")
    assert all(checks.values()),checks
    browser.close()
    print('PASS: certified text capacities, named heading, vertical alignment and preserved content')
