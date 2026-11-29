"""Opt-in browser proof of concept for a real pinned Konva browser bundle."""
import argparse
import base64
import io
import json
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from browser_harness import editor_html

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1440,'height':1000})
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_content(editor_html())
        page.add_script_tag(path=str(args.bundle.resolve()))
        page.add_script_tag(path=str(ROOT/'benchmarks/konva-prototype.js'))
        result=page.evaluate(r"""async()=>{
          const theme=themes.find(t=>t.id==='science');
          const photo='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIHWP4z8DwHwAFgAI/ScLbtAAAAABJRU5ErkJggg==';
          project=validate({theme,slides:[{...blank(),layout:'free',heading:'Пример',body:'Данные 42',source:'Источник',notes:'Доклад',elements:[
           {kind:'rect',x:10,y:15,w:40,h:30,color:'#dddddd',group:'g'},
           {kind:'text',x:12,y:17,w:36,h:15,text:'Данные 42',font:30,color:'#182b48',group:'g'},
           {kind:'ellipse',x:60,y:20,w:20,h:20,color:'#126c68',locked:true},
           {kind:'photo',x:65,y:55,w:20,h:20,image:photo,alt:'Учебный пример'},
           {kind:'text',x:10,y:75,w:50,h:10,text:'Источник',font:18,color:'#182b48'}
          ]}]});selected=0;changed();
          const source=slide(),before=JSON.stringify(project);
          const host=document.createElement('div');host.style.cssText='position:fixed;left:0;top:0;width:960px;height:540px;z-index:10000';document.body.append(host);
          const started=performance.now(),engine=await KonvaPrototype.create(host,source,theme);
          const buildMs=performance.now()-started;
          const group=engine.select([1]),next=engine.moveSelection(5,3);
          const intact=JSON.stringify(project)===before&&next.elements[0].x===15&&next.elements[1].x===17&&
             next.elements[2].x===60&&next.elements[1].text==='Данные 42'&&next.notes==='Доклад'&&next.source==='Источник';
          let stale=false,bounds=false,protectedNode=engine.select([2]).length===0;
          try{engine.accept({...source,notes:'Другой'})}catch{stale=true}
          engine.select([0]);
          try{engine.moveSelection(99,0)}catch{bounds=true}
          engine.select([4]);engine.moveSelection(2,1);
          const accumulated=engine.accept(source);
          if(accumulated.elements[0].x!==15||accumulated.elements[4].x!==12)throw Error('Earlier geometry lost');
          const accepted=engine.accept(source);
          engine.destroy();host.remove();
          // Apply through the existing native document format, not a canvas screenshot.
          project.slides[0]=accepted;changed();
          const updated=slide().elements[0].x===15;
          const exportText=slide().elements[1].text;
          document.getElementById('undo').click();
          const undo=JSON.stringify(project)===before;
          return {version:Konva.version,buildMs,group,intact,stale,bounds,protectedNode,updated,undo,exportText,accepted};
        }""")
        assert result['version']=='10.11.0',result
        assert result['group']==[0,1] and all(result[k] for k in ('intact','stale','bounds','protectedNode','updated','undo')),result
        page.evaluate('(s)=>{project=validate({...project,slides:[s]});selected=0;changed()}',result.pop('accepted'))
        raw=base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'))
        ppt=Presentation(io.BytesIO(raw))
        assert len(ppt.slides)==1
        shapes=ppt.slides[0].shapes
        assert any(getattr(sh,'text','')=='Данные 42' for sh in shapes)
        assert any(getattr(sh,'text','')=='Источник' for sh in shapes)
        assert not errors,errors
        (args.output/'native-export.pptx').write_bytes(raw)
        result['limitations']='Single synthetic slide; no performance superiority or full feature parity inferred.'
        (args.output/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(result,ensure_ascii=False,indent=2))
        browser.close()
    return 0
if __name__=='__main__':raise SystemExit(main())
