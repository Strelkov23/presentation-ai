from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
import base64,io,re
root=Path(__file__).resolve().parents[1]
def inline(m):
    s=(root/m[1]).read_text()
    if m[1]=='ai.js':s=s.replace("location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname)",'true')
    return '<script>'+s.replace('</script','<\\/script')+'</script>'
html=re.sub(r'<script src="([^"]+)"></script>',inline,(root/'index.html').read_text())
html=html.replace('<script>', '''<script>window.fetch=async (url,options)=>({ok:true,json:async()=>url==='/api/models'?{models:['demo:local']}:{slides:[{layout:'title',heading:'Доклад'},{layout:'body',heading:'Этапы',body:'1. Сбор данных\\n2. Анализ\\n3. Проверка',notes:'Заметки',source:'Статья, с. 2'}]}});</script><script>''',1)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];dialogs=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:(dialogs.append(d.message),d.accept()));page.set_content(html)
    out=page.evaluate('''()=>{const old=JSON.stringify(project);const input=validate({theme:{...themes[0],bg:'#ffffff',fg:'#eeeeee',ac:'#dddddd'},slides:[{...blank(),heading:'Тезисы',body:Array.from({length:12},(_,i)=>'Тезис '+(i+1)).join('\\n'),source:'Статья, с. 15',notes:'Доклад'},{...blank(),heading:'Защищённый',theme:themes[1],body:'Ручной текст'}]});const snapshot=JSON.stringify(input);const r=finishNewDeck(input,4,true);const limited=finishNewDeck(input,2,true);return {r,limited,input,unchanged:old===JSON.stringify(project)&&snapshot===JSON.stringify(input)}}''')
    assert out['unchanged'];r=out['r']['deck'];assert len(r['slides'])==4,out['r'];assert '\n'.join(s['body'] for s in r['slides'][:3])==out['input']['slides'][0]['body'];assert r['slides'][-1]==out['input']['slides'][-1];assert r['theme']==out['input']['theme'];assert len(out['limited']['deck']['slides'])==2
    page.click('#generate');page.fill('#topic','Моя статья');page.fill('#material','[Источник: test.txt]\nПервый тезис. Второй тезис. Третий тезис.');page.select_option('#genTheme','science');page.check('#autoFinish');page.click('#make');assert page.locator('#gen').is_hidden();assert 'Автооформление' in dialogs[-1];assert page.evaluate("project.theme.id==='science'&&project.slides[1].layout==='free'&&project.slides[1].source.includes('test.txt')"),page.evaluate('project');page.click('#undo');assert page.evaluate('project.slides.length===4')
    page.click('#generate');page.fill('#topic','Доклад');page.select_option('#genmode','pipeline');page.click('#makeai');page.wait_for_function("document.getElementById('gen').hidden");assert page.evaluate("project.slides[1].layout==='free'&&project.slides[1].notes==='Заметки'&&project.slides[1].source==='Статья, с. 2'")
    raw=page.evaluate("async()=>await makePptx().write({outputType:'base64'})");deck=Presentation(io.BytesIO(base64.b64decode(raw)));assert len(deck.slides)==2;assert any('Сбор данных' in getattr(sh,'text','') for sh in deck.slides[1].shapes);assert not errors,errors
    b.close();print('PASS: one-step offline and mock AI finishing, limits, exact content, sources, selected theme, protected slide, PPTX, undo')
