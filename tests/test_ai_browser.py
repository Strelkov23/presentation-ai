import json, threading, sys
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

def fake(path,payload=None):
    if path=='/api/tags':return {'models':[{'name':'demo:local'}]}
    return {'response':json.dumps({'slides':[{'heading':'Тест ИИ'},{'heading':'Вывод','body':'Черновик','notes':'Текст выступления'}]})}
with patch.object(server,'local_api',side_effect=fake):
    http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1400,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.on('dialog',lambda d:d.accept());page.goto(f'http://127.0.0.1:{http.server_port}',wait_until='load',timeout=8000)
            page.click('#generate');page.select_option('#genmode','ai');page.fill('#topic','Тема');page.click('#loadmodels');page.wait_for_function("document.getElementById('aimodel').value==='demo:local'");page.click('#makeai');page.wait_for_function("project.slides[0].heading==='Тест ИИ'");assert page.evaluate('project.slides[1].notes')=='Текст выступления';page.click('#undo');assert page.evaluate('project.slides.length')==4;assert not errors,errors;b.close();print('PASS: local AI UI, HTTP, model selection, generation, undo')
    finally:http.shutdown();http.server_close();thread.join()
