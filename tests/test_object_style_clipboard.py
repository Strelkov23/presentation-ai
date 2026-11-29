"""Style clipboard preserves every non-style field, native export and undo."""
import base64,io
from playwright.sync_api import sync_playwright
from pptx import Presentation
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    page.evaluate("""()=>{
      const make=(text,x,y,style={})=>({kind:'text',text,x,y,w:37,h:22,font:22,color:'#222222',...style});
      project=validate({theme:themes[0],slides:[
        {...blank(),layout:'free',elements:[make('Образец',5,10,{font:28,color:'#234567',bold:true,italic:true,align:'center',letterSpacing:1})]},
        {...blank(),layout:'free',elements:[make('Первый тезис',5,10,{group:'pair',appearStep:1}),make('Второй тезис',50,10,{group:'pair',appearStep:2})]},
        {...blank(),layout:'free',elements:[make('Защищённый',5,10,{group:'protected',locked:true}),make('Связанный',50,10,{group:'protected'})]}
      ]});selected=0;changed();
      document.getElementById('copyObjectStyle').click();
      selected=1;refresh();
      window.before=JSON.stringify(project);
      window.original=JSON.parse(JSON.stringify(slide().elements));
      document.getElementById('selectAllObjects').click();
      document.getElementById('pasteObjectStyle').click();
    }""")
    assert page.locator('#objectStyleDialog').evaluate('(d)=>d.open')
    assert page.evaluate('JSON.stringify(project)===before')
    page.on('dialog',lambda d:d.accept())
    page.click('#objectStyleApply')
    assert page.evaluate("""()=>{
      const keys=['text','x','y','w','h','group','appearStep','appearEffect','locked','hidden','kind'];
      return slide().elements.every((o,i)=>keys.every(k=>o[k]===original[i][k])&&o.color==='#234567'&&o.font===28&&o.bold&&o.italic&&o.align==='center');
    }""")
    raw=page.evaluate("async()=>await makePptx().write({outputType:'base64'})")
    deck=Presentation(io.BytesIO(base64.b64decode(raw)))
    runs=[r for sh in deck.slides[1].shapes if sh.has_text_frame for p in sh.text_frame.paragraphs for r in p.runs if 'тезис' in r.text]
    assert len(runs)==2 and all(r.font.bold and r.font.italic and str(r.font.color.rgb)=='234567' for r in runs)
    page.click('#undo')
    assert page.evaluate('JSON.stringify(project)===before')
    assert page.evaluate("""()=>{
      const a=project.slides[2].elements,clip=copiedObjectStyle(project.slides[0].elements[0],themes[0]);
      return styledObjects(a,[1],clip)===null&&styledObjects(a,[0,1],clip)===null&&styledObjects(project.slides[1].elements,[0],clip)===null;
    }""")
    browser.close()
    print('PASS: cross-slide style clipboard, grouped targets, protected objects, native export and undo')
