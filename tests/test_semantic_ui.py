from pathlib import Path
import sys, tempfile, os, threading, urllib.request
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
import server
from unittest.mock import patch

def mock_api(path,payload=None):
    if path=='/api/tags':return {'models':[{'name':'bge-m3:latest','digest':'mock'}]}
    return {'embeddings':[[1.,0.] if any(k in t for k in ('завод','индустрия')) else [0.,1.] for t in payload['input']]}
with tempfile.TemporaryDirectory() as tmp:
    os.environ['PRESENTATION_KNOWLEDGE_DB']=str(Path(tmp)/'knowledge.sqlite3')
    http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start();base=f'http://127.0.0.1:{http.server_port}'
    mock=patch.object(server,'local_api',mock_api);mock.start()
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1400,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
            # Browser uses inline assets and an explicit test bridge to the real HTTP API.
            import re
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            def api(path, payload):
                try:
                    with opener.open(urllib.request.Request(base+path,data=None if payload is None else payload.encode(),headers={'Content-Type':'application/json'}),timeout=10) as res:return {'ok':True,'data':__import__('json').load(res)}
                except urllib.error.HTTPError as e:return {'ok':False,'data':__import__('json').load(e)}
            page.expose_function('testApi',api)
            html=(root/'index.html').read_text()
            def inline(m):
                js=(root/m.group(1)).read_text()
                if m.group(1)=='knowledge.js':js=js.replace("location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname)", 'true')
                return '<script>'+js.replace('</script','<\\/script')+'</script>'
            html=re.sub(r'<script src="([^"]+)"></script>',inline,html)
            html=html.replace('<script>', '<script>window.fetch=async (path,options={})=>{const r=await window.testApi(path,options.body??null);return {ok:r.ok,json:async()=>r.data}};</script><script>',1)
            page.set_content(html);page.click('#generate');page.locator('#knowledgePanel summary').click();page.locator('#docfiles').set_input_files({'name':'research.txt','mimeType':'text/plain','buffer':('завод выпускает продукцию.').encode()});page.click('#kbAdd');page.wait_for_function("document.getElementById('kbStatus').textContent.includes('добавлено') && !document.getElementById('kbAdd').disabled");page.click('#kbIndex');page.wait_for_function("document.getElementById('kbSemanticStatus').textContent.includes('индекс готов')");page.check('#kbSemantic');page.fill('#topic','индустрия');page.click('#kbTopic');page.wait_for_function("document.querySelectorAll('#kbResults input').length > 0");assert 'близость 1.00' in page.locator('#kbResults').inner_text();page.click('#kbApply');assert 'завод выпускает продукцию' in page.input_value('#material');assert not errors,errors;b.close();print('PASS: semantic index, search without shared keywords, score display, source insertion')
    finally:mock.stop();http.shutdown();http.server_close();thread.join()
