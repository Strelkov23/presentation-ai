"""Imported templates participate in deck-wide automatic formatting, opt-in only."""
import json
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

def slot(x,y,w,h,size=30):
    return {'type':'text','position':{'x':x,'y':y},'size':{'width':w,'height':h},
            'font':{'size':size},'decorative':False,'runs':[{'text':'DEMO 98765'}]}
def layout(name,body):
    return {'id':name,'components':[{'elements':[slot(80,90,1100,115,48),*body]}]}
fixture={'layouts':[
    layout('horizontal',[slot(80,250,510,260),slot(670,250,510,260)]),
    layout('vertical',[slot(80,250,1100,145),slot(80,435,1100,145)]),
    layout('duplicate',[slot(80,250,510,260),slot(670,250,510,260)])]}
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.locator('#genTemplateFile').set_input_files({'name':'layouts.json','mimeType':'application/json','buffer':json.dumps(fixture).encode()})
    page.wait_for_function("document.getElementById('genTemplateStatus').textContent.includes('Загружено макетов: 2')")
    result=page.evaluate(r"""()=>{
      const api=PresentationTemplateGeometry,t=themes[0];
      const slides=[{...blank(),layout:'title',heading:'Пример'},
        {...blank(),heading:'Природа',body:'Леса и реки.\nКлимат и почва.',source:'Учебный материал',notes:'Доклад'},
        {...blank(),heading:'Растения',body:'Листья и корни.\nСтебли и цветы.',source:'Учебный материал'},
        {...blank(),layout:'free',heading:'Защищённый',elements:[{kind:'text',x:10,y:15,w:40,h:15,text:'Ручной',locked:true}]}];
      const source=validate({theme:t,slides}),before=JSON.stringify(source),bank=api.generationLayouts(),token=JSON.stringify(api.generationToken());
      const generated=finishNewDeck(source,4,true,{rhythm:'varied',templateLayouts:bank});
      const disabled=finishNewDeck(source,4,false,{templateLayouts:bank});
      const normal=finishNewDeck(source,4,true,{rhythm:'varied'});
      const copy=api.generationLayouts();copy[0].heading.x=999;
      const isolated=api.generationLayouts()[0].heading.x!==999;
      document.getElementById('genTemplateUse').checked=false;
      const optOut=api.generationLayouts().length===0&&token!==JSON.stringify(api.generationToken());
      return {bank:bank.length,count:generated.importedCount,normal:normal.importedCount,disabled:JSON.stringify(disabled.deck)===before,
       intact:generated.deck.slides.every((s,i)=>['heading','body','notes','source'].every(k=>s[k]===source.slides[i][k])),
       protected:JSON.stringify(generated.deck.slides[3])===JSON.stringify(source.slides[3]),
       distinct:JSON.stringify(generated.deck.slides[1].elements.map(e=>[e.x,e.y,e.w,e.h]))!==JSON.stringify(generated.deck.slides[2].elements.map(e=>[e.x,e.y,e.w,e.h])),
       unchanged:JSON.stringify(source)===before,isolated,optOut,clean:!JSON.stringify(generated).includes('DEMO 98765')};
    }""")
    assert result['bank']==2 and result['count']==2 and result['normal']==0,result
    assert all(result[k] for k in ('disabled','intact','protected','distinct','unchanged','isolated','optOut','clean')),result
    page.evaluate("document.getElementById('genTemplateClear').click()")
    assert page.evaluate('PresentationTemplateGeometry.generationLayouts().length===0')
    browser.close()
    print('PASS: imported geometry bank, duplicate removal, rhythm, opt-in, protected slides, no demo text')
