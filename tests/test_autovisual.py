from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
import io, base64, re
p=Path(__file__).resolve().parents[1]
s=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+ (p/m[1]).read_text().replace('</script','<\\/script')+'</script>',(p/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.set_content(s)
    page.evaluate('''()=>{project=validate({theme:themes[1],slides:[{...blank(),heading:'Тезисы',body:'Первый тезис\\nВторой тезис\\nТретий тезис',source:'Статья, с. 15',notes:'Доклад'},{...blank(),heading:'Хронология',body:'2024 — Начало исследования\\n2025 — Завершение исследования'},{...blank(),heading:'Процесс',body:'1. Сбор данных\\n2. Анализ\\n3. Проверка'},{...blank(),heading:'Таблица',body:'2024 | 20\\n2025 | 40'},{...blank(),heading:'Длинный',body:'Слишком длинная строка '.repeat(9)+'\\nКороткая'},{...blank(),layout:'free',heading:'Ручной',body:'A\\nB'}]});selected=0;changed();window.before=JSON.stringify(project)}''')
    page.click('[data-tool=elements]');page.click('#autoVisualOpen');assert page.locator('#autoVisualList .slide').count()==3,page.locator('#autoVisualSummary').inner_text()
    assert 'Хронология' in page.locator('#autoVisualList').inner_text() and 'Последовательность' in page.locator('#autoVisualList').inner_text()
    assert page.evaluate('JSON.stringify(project)===window.before');page.locator('#autoVisualList input[data-index="1"]').uncheck();page.click('#autoVisualApply');assert page.evaluate('project.slides.map(s=>s.layout).join(",")==="free,body,free,body,body,free"')
    assert page.evaluate('''()=>{const old=JSON.parse(window.before);return project.slides.every((s,i)=>['heading','body','notes','source','kicker'].every(k=>s[k]===old.slides[i][k]))}''')
    assert page.evaluate('slide().elements.some(o=>o.text==="Статья, с. 15")');assert page.evaluate('slide().elements.every(o=>o.x+o.w<=100.001&&o.y+o.h<=100.001)');page.click('#undo');assert page.evaluate('JSON.stringify(project)===window.before');page.click('#redo');assert page.evaluate('slide().layout==="free"')
    raw=page.evaluate("async()=>await makePptx().write({outputType:'base64'})");r=Presentation(io.BytesIO(base64.b64decode(raw)));assert len(r.slides)==6;assert any(getattr(sh,'text','')=='Первый тезис' for sh in r.slides[0].shapes);assert any(getattr(sh,'text','')=='Статья, с. 15' for sh in r.slides[0].shapes)
    page.click('#autoVisualOpen');assert page.locator('#autoVisualList .slide').count()==1;page.locator('#autoVisualList input').uncheck();assert page.locator('#autoVisualApply').is_disabled();page.click('#autoVisualClose');assert not errors,errors
    print('PASS: classification, preview, selective apply, preserved content, excluded table/long/manual slides, undo/redo, native PPTX, no browser errors');b.close()
