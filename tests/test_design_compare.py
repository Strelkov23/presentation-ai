from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
import re, io, base64
p=Path(__file__).resolve().parents[1]
s=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+ (p/m[1]).read_text().replace('</script','<\\/script')+'</script>',(p/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.set_content(s)
    page.evaluate('''()=>{project.slides[1].body='2025 | 42\\n2026 | 54';project.slides[1].source='Исходные данные';project.slides[1].notes='Заметки';project.slides[2].theme={...themes[0]};project.slides.push({...blank(),layout:'free',elements:validElements([{kind:'text',text:'Ручной объект',x:10,y:15,w:40,h:15,font:24,color:'#ffffff'}])});project.slides.push({...blank(),body:Array.from({length:10},(_,i)=>'Тезис '+i).join('\\n')});changed();window.before=JSON.stringify(project)}''')
    page.click('#smartDesign');page.click('#designCompare');assert page.locator('#designCompareCards .slide').count()==3
    assert page.evaluate('new Set([...document.querySelectorAll("#designCompareCards .slide")].map(n=>n.style.background)).size===3')
    assert 'из 6' in page.locator('#designCompareCards').inner_text();assert 'не оценка художественного качества' in page.locator('#designCompareHint').inner_text()
    page.select_option('#designCompareSlide','5');assert page.locator('#designCompareCards').inner_text().count('Более 8 тезисов')==3
    page.select_option('#designCompareSlide','2');assert page.evaluate('new Set([...document.querySelectorAll("#designCompareCards .slide")].map(n=>n.style.background)).size===1')
    page.select_option('#designCompareSlide','1');assert page.locator('#designCompareCards .slide.chart').count()==3
    page.locator('#designCompareCards button').nth(2).click();assert page.locator('#designProfile').input_value()=='contrast';assert page.locator('#designCompareCards button[aria-pressed=true]').count()==1
    assert page.evaluate('JSON.stringify(project)===window.before')
    page.click('#designApply');assert page.evaluate('project.slides[0].theme.id==="smart-science-contrast" && project.slides[1].layout==="chart" && project.slides[2].theme.id==="science"')
    assert page.evaluate('''()=>{const old=JSON.parse(window.before);return project.slides.every((s,i)=>['heading','body','source','notes','kicker','image','elements'].every(k=>JSON.stringify(s[k]??(k==='elements'?[]:''))===JSON.stringify(old.slides[i][k]??(k==='elements'?[]:''))))}''')
    page.click('#undo');assert page.evaluate('JSON.stringify(project)===window.before');page.click('#redo');assert page.evaluate('project.slides[0].theme.id==="smart-science-contrast"')
    raw=page.evaluate("async()=>await makePptx().write({outputType:'base64'})");r=Presentation(io.BytesIO(base64.b64decode(raw)));assert len(r.slides)==6;assert any(getattr(sh,'text','')=='Ручной объект' for sh in r.slides[4].shapes)
    page.click('#smartDesign');page.click('#designCompare');page.select_option('#designAudience','business');assert not page.locator('#designComparePanel').is_visible();page.click('#designCompare');assert page.locator('#designCompareCards .slide').count()==3;page.click('#designCancel');assert not page.locator('#designComparePanel').is_visible()
    page.set_viewport_size({'width':390,'height':850});page.locator('#smartDesign').evaluate('n=>n.click()');page.click('#designCompare');assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+2');page.click('#designCancel');assert not errors,errors
    print('PASS: 3 variants, all-slide audit, sample switch, protected slides, no mutation before apply, selected style, content, undo/redo, native PPTX, stale comparison reset, narrow viewport');b.close()
