"""Verify the opt-in packaged editor through a real static HTTP origin."""
import argparse
import functools
import threading
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--site',required=True,type=Path)
    args=parser.parse_args()
    handler=functools.partial(SimpleHTTPRequestHandler,directory=str(args.site.resolve()))
    http=ThreadingHTTPServer(('127.0.0.1',0),handler)
    thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(args=['--no-sandbox'])
            page=browser.new_page(viewport={'width':1440,'height':1000})
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{http.server_port}/')
            page.evaluate("""()=>{
              project=validate({theme:themes[0],slides:[{...blank(),layout:'free',heading:'Тема',elements:[
                {kind:'rect',x:10,y:15,w:30,h:30,color:'#cccccc',group:'g'},
                {kind:'text',x:12,y:17,w:25,h:12,text:'Текст',group:'g'},
                {kind:'rect',x:65,y:50,w:20,h:20,color:'#126c68'}
              ]}]});selected=0;changed();window.before=JSON.stringify(project);
              document.getElementById('konvaEditOpen').click();
            }""")
            page.wait_for_function("!document.getElementById('konvaPreview').disabled")
            page.click('[data-konva-nudge="1,0"]')
            page.click('#konvaPreview')
            assert page.locator('#konvaNativePreview .slide').count()==1
            assert page.evaluate('JSON.stringify(project)===before')
            page.click('#konvaApply')
            assert page.evaluate("slide().elements[0].x===11&&slide().elements[1].x===13")
            page.click('#undo')
            assert page.evaluate('JSON.stringify(project)===before')
            page.evaluate("document.getElementById('konvaEditOpen').click()")
            page.wait_for_function("!document.getElementById('konvaPreview').disabled")
            page.click('[data-konva-nudge="1,0"]')
            page.click('#konvaClose')
            assert page.evaluate('JSON.stringify(project)===before')
            assert not errors,errors
            browser.close()
            print('PASS: packaged Konva editor, group nudge, native preview, apply, undo, discard')
    finally:http.shutdown();http.server_close();thread.join()
if __name__=='__main__':main()
