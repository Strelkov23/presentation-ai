from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
import base64, io
p=Path(__file__).resolve().parents[1];s=(p/'index.html').read_text()
for f in ['vendor/pptxgen.bundle.js','app.js','free.js','library.js','ai.js','documents.js','design.js','visuals.js']:
 s=s.replace(f'<script src="{f}"></script>', '<script>'+ (p/f).read_text().replace('</script','<\\/script')+'</script>')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.set_content(s)
 page.evaluate('''()=>{project.slides[1].body='2025 | 42\\n2026 | 54';project.slides[1].source='Тестовые данные';project.slides[2].theme={...themes[0]};project.slides.push({...blank(),layout:'free',elements:validElements([{kind:'text',text:'Ручной объект',x:10,y:15,w:40,h:15,font:24,color:'#ffffff'}])});project.slides.push({...blank(),body:Array.from({length:10},(_,i)=>'Тезис '+i).join('\\n')});changed();window.before=JSON.stringify(project)}''')
 page.click('#smartDesign');assert page.locator('#designPreviews .slide').count()==3
 assert 'Более 8 тезисов' in page.locator('#designIssues').inner_text()
 page.select_option('#designAudience','education');page.select_option('#designProfile','contrast');assert page.evaluate('JSON.stringify(project)===window.before')
 page.click('#designApply');assert page.evaluate("project.slides[1].layout==='chart' && project.slides[2].theme.id==='science' && project.slides[4].theme.id===JSON.parse(window.before).theme.id")
 assert page.evaluate('''()=>{const old=JSON.parse(window.before);return project.slides.every((s,i)=>['heading','body','source','notes','kicker'].every(k=>s[k]===old.slides[i][k]))}''')
 assert page.evaluate('project.slides.filter(s=>s.theme.id.startsWith("smart-")).every(s=>contrast(s.theme.bg,s.theme.ac)>=4.5&&contrast(s.theme.bg,s.theme.fg)>=4.5)')
 page.click('#undo');assert page.evaluate('JSON.stringify(project)===window.before');page.click('#redo');assert page.evaluate("project.slides[1].layout==='chart'")
 page.click('#smartDesign');page.select_option('#designProfile','editorial');page.click('#designApply');assert page.evaluate("project.slides[0].theme.id==='smart-education-editorial'")
 page.evaluate('applyTheme(themes[1])');assert page.evaluate("project.slides[0].theme===null && project.slides[2].theme.id==='science' && project.slides[4].layout==='free'");page.click('#undo');assert page.evaluate("project.slides[0].theme.id==='smart-education-editorial'")
 page.click('#audit');assert 'Визуальная проверка' in page.locator('#auditResults').inner_text();page.click('#auditClose')
 raw=page.evaluate("async()=>await makePptx().write({outputType:'base64'})");r=Presentation(io.BytesIO(base64.b64decode(raw)));assert len(r.slides)==6;assert any(getattr(sh,'text','')=='Ручной объект' for sh in r.slides[4].shapes)
 page.set_viewport_size({'width':390,'height':850});page.click('#smartDesign');assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+2');page.click('#designCancel');assert not errors,errors
 print('PASS: preview, protection, safe chart, content preservation, contrast, undo/redo, repeat design, audit, PPTX, narrow viewport');b.close()
