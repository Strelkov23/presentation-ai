"""Fixed grid/flex geometry, no imported demo values, no unsafe layout guesses."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    r=page.evaluate(r"""()=>{
      const api=PresentationTemplateGeometry;
      const slot=(w,h)=>({type:'text',size:{width:w,height:h},font:{size:30},decorative:false,runs:[{text:'DEMO 123'}]});
      const group=()=>({type:'group',size:{width:510,height:170},children:[{...slot(490,150),position:{x:10,y:10}}]});
      const grid={type:'grid',size:{width:1100,height:170},columns:2,rows:1,column_gap:80,children:[group(),group()]};
      const flex={type:'flex',size:{width:510,height:380},direction:'column',gap:40,children:[group(),group()]};
      const header={...slot(1100,110),position:{x:0,y:0},font:{size:48}};
      const data={layouts:[{id:'grid',components:[{position:{x:80,y:100},elements:[header]},{position:{x:80,y:280},elements:[grid]}]}]};
      const extracted=api.extract(data),theme=themes[0];
      const source={...blank(),heading:'Экономика',body:'Выпуск 42 тонны.\nРост +5%.',source:'Учебные данные'};
      const options=api.candidates(source,theme,extracted);
      const bad={...grid,children:[{...group(),position:{x:0,y:0}},{...group(),position:{x:0,y:0}}]};
      const wrapped={type:'flex',wrap:true,direction:'row',size:{width:1100,height:380},
        column_gap:80,row_gap:40,children:[group(),group(),group(),group()]};
      const wrappedData={layouts:[{id:'wrapped',components:[{position:{x:80,y:60},elements:[header]},
        {position:{x:80,y:190},elements:[wrapped]}]}]};
      const four={...source,body:'Первый тезис\nВторой тезис\nТретий тезис\nЧетвёртый тезис'};
      const wrappedLayouts=api.extract(wrappedData),wrappedOptions=api.candidates(four,theme,wrappedLayouts);
      const vertical={...wrapped,direction:'column',size:{width:1100,height:380}};
      const centered={...wrapped,children:[group(),group(),group()],justify_content:'center'};
      return {grid:api.containerPositions(grid),flex:api.containerPositions(flex),bad:api.containerPositions(bad),
        wrap:api.containerPositions({...flex,wrap:true}),rowWrap:api.containerPositions(wrapped),
        columnWrap:api.containerPositions(vertical),centered:api.containerPositions(centered),
        overflow:api.containerPositions({...wrapped,size:{width:1100,height:379}}),
        dynamic:api.containerPositions({...wrapped,children:[{...group(),layout:{grow:1}},group()]}),
        padding:api.containerPositions({...wrapped,padding:{left:10}}),
        wrappedSlots:wrappedLayouts[0]?.body.length,
        wrappedPreserved:wrappedOptions.length===1&&isSafeVisualTransformation(four,wrappedOptions[0].next)&&wrappedOptions[0].next.body===four.body,
        extracted:extracted[0].body.length,
        options:options.length,clean:options.every(o=>!JSON.stringify(o).includes('DEMO 123')),
        intact:options.every(o=>isSafeVisualTransformation(source,o.next))};
    }""")
    assert r['grid']==[{'x':0,'y':0},{'x':590,'y':0}],r
    assert r['flex']==[{'x':0,'y':0},{'x':0,'y':210}],r
    assert r['bad'] is None and r['wrap']==r['flex'],r
    assert r['rowWrap']==[{'x':0,'y':0},{'x':590,'y':0},{'x':0,'y':210},{'x':590,'y':210}],r
    assert r['columnWrap']==[{'x':0,'y':0},{'x':0,'y':210},{'x':590,'y':0},{'x':590,'y':210}],r
    assert r['centered']==[{'x':0,'y':0},{'x':590,'y':0},{'x':295,'y':210}],r
    assert r['overflow'] is None and r['dynamic'] is None and r['padding'] is None,r
    assert r['wrappedSlots']==4 and r['wrappedPreserved'],r
    assert r['extracted']==2 and r['options']==1 and r['clean'] and r['intact'],r
    browser.close()
    print('PASS: bounded fixed grids and flex lists, safe content preservation')
