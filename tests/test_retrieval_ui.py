from pathlib import Path
import sys, tempfile, os, threading, urllib.request
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
import server
with tempfile.TemporaryDirectory() as tmp:
    os.environ['PRESENTATION_KNOWLEDGE_DB']=str(Path(tmp)/'knowledge.sqlite3')
    http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start();base=f'http://127.0.0.1:{http.server_port}'
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1400,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
            # Browser uses inline assets and an explicit test bridge to the real HTTP API.
            import re
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            def api(path, payload):
                if path=='/api/models':return {'ok':True,'data':{'models':['test:local']}}
                if path=='/api/generate':
                    body=__import__('json').loads(payload);assert '[Источник: research.txt]' in body['material'];return {'ok':True,'data':{'slides':[{'heading':body['topic'],'layout':'title'},{'heading':'Материал','body':'Проверка','layout':'body'}]}}
                try:
                    with opener.open(urllib.request.Request(base+path,data=None if payload is None else payload.encode(),headers={'Content-Type':'application/json'}),timeout=10) as res:return {'ok':True,'data':__import__('json').load(res)}
                except urllib.error.HTTPError as e:return {'ok':False,'data':__import__('json').load(e)}
            page.expose_function('testApi',api)
            html=(root/'index.html').read_text()
            def inline(m):
                js=(root/m.group(1)).read_text()
                if m.group(1) in ('knowledge.js','ai.js'):js=js.replace("location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname)", 'true')
                return '<script>'+js.replace('</script','<\\/script')+'</script>'
            html=re.sub(r'<script src="([^"]+)"></script>',inline,html)
            html=html.replace('<script>', '<script>window.fetch=async (path,options={})=>{const r=await window.testApi(path,options.body??null);return {ok:r.ok,json:async()=>r.data}};</script><script>',1)
            page.set_content(html);page.click('#generate');page.locator('#knowledgePanel summary').click();page.locator('#docfiles').set_input_files({'name':'research.txt','mimeType':'text/plain','buffer':'Показатели промышленного производства. Межотраслевой баланс.'.encode()});page.click('#kbAdd');page.wait_for_function("document.getElementById('kbStatus').textContent.includes('добавлено') && !document.getElementById('kbAdd').disabled")
            page.fill('#topic','промышленные производства');page.fill('#material','Мой исходный текст');page.check('#kbAuto');page.click('#make');page.wait_for_function("document.getElementById('gen').hidden");assert page.evaluate("project.slides.some(s=>s.source.includes('research.txt'))");assert 'Мой исходный текст' in page.input_value('#material')
            page.click('#generate');page.fill('#topic','планета орбита');page.fill('#material','');page.click('#make');page.wait_for_function("document.getElementById('kbAutoStatus').textContent.includes('нет совпадений')");assert not page.locator('#gen').is_hidden();assert page.input_value('#material')==''
            page.fill('#topic','баланс');page.select_option('#genmode','pipeline');page.click('#makeai');page.wait_for_function("document.getElementById('gen').hidden");assert page.evaluate('project.slides[0].heading')=='баланс';assert not errors,errors;b.close();print('PASS: auto retrieval, summary, no-match safety, AI mock with source context')
    finally:http.shutdown();http.server_close();thread.join()
