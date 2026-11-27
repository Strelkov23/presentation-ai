import sys,threading,json,urllib.request,urllib.error
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
from test_documents import word,excel,pdf
http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
try:
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1400,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept());
        # Browser navigation to loopback is blocked in the sandbox. Execute the real UI
        # in a blank page and bridge fetch to the actual local HTTP handler via Python.
        root=Path(__file__).resolve().parents[1];html=(root/'index.html').read_text()
        for name in ['vendor/pptxgen.bundle.js','app.js','free.js','library.js','ai.js','documents.js','design.js','visuals.js']:
            js=(root/name).read_text()
            if name=='documents.js':js=js.replace("local=location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname)", 'local=true')
            html=html.replace(f'<script src="{name}"></script>', '<script>'+js.replace('</script','<\\/script')+'</script>')
        def bridge(path,body):
            req=urllib.request.Request(f'http://127.0.0.1:{http.server_port}'+path,data=body.encode(),headers={'Content-Type':'application/json'})
            try:
                with urllib.request.urlopen(req,timeout=10) as res:return {'ok':True,'data':json.load(res)}
            except urllib.error.HTTPError as e:return {'ok':False,'data':json.load(e)}
        page.expose_function('httpBridge',bridge)
        html=html.replace('<script>', '<script>window.fetch=async (path,options)=>{const r=await window.httpBridge(path,options.body);return {ok:r.ok,json:async()=>r.data}};</script><script>',1)
        page.set_content(html);page.click('#generate');page.fill('#material','Старый материал');page.locator('#docfiles').set_input_files([{'name':'source.docx','mimeType':'application/octet-stream','buffer':word()},{'name':'table.xlsx','mimeType':'application/octet-stream','buffer':excel()},{'name':'analysis.pdf','mimeType':'application/pdf','buffer':pdf()}]);page.click('#docreplace');page.wait_for_function("document.getElementById('material').value.includes('Second page')");value=page.input_value('#material');assert 'Старый материал' not in value and 'ВВП | 42' in value and '2026 | 42' in value and '[Источник: analysis.pdf]' in value;assert 'формулы не вычисляются' in page.locator('#docreport').text_content();page.locator('#docfiles').set_input_files({'name':'notes.txt','mimeType':'text/plain','buffer':'Дополнение'.encode()});page.click('#docappend');page.wait_for_function("document.getElementById('material').value.includes('Дополнение')");assert page.input_value('#material').startswith(value);previous=page.input_value('#material');page.locator('#docfiles').set_input_files({'name':'invalid.pdf','mimeType':'application/pdf','buffer':b'broken'});page.click('#docreplace');page.wait_for_function("document.getElementById('docreport').textContent.includes('без изменений')");assert page.input_value('#material')==previous;page.click('#make');page.wait_for_function("document.getElementById('gen').hidden");assert page.evaluate('project.slides.length')>1;assert not errors,errors;b.close();print('PASS: document import, multiple files, append/replace, failed import preservation, source-to-slides')
finally:http.shutdown();http.server_close();thread.join()
