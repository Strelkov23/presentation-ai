"""Regression: flagged-slide navigation and non-destructive design."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import re
p=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+ (p/m[1]).read_text().replace('</script','<\\/script')+'</script>',(p/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1440,'height':1000})
    errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(html)
    page.evaluate("""()=>{project.slides=Array.from({length:15},(_,i)=>({...blank(),layout:'body',heading:'Тема '+i,body:'Короткий тезис'}));project.slides[13].body=Array.from({length:10},(_,i)=>'Тезис '+i).join('\\n');selected=0;changed();window.before=JSON.stringify(project)}""")
    page.click('#deckReviewOpen')
    assert page.locator('#deckReviewGrid button').count()==12
    page.check('#deckReviewFlagged')
    assert page.locator('[data-review-index="13"]').count()==1
    assert 'всего слайдов: 15' in page.locator('#deckReviewStatus').inner_text()
    assert page.evaluate('JSON.stringify(project)===window.before')
    page.locator('[data-review-index="13"]').click()
    assert page.evaluate('selected===13')
    page.click('#deckReviewOpen')
    assert not page.locator('#deckReviewFlagged').is_checked()
    assert page.locator('[data-review-index="13"]').count()==1
    page.click('#deckReviewClose')
    page.evaluate("""()=>{project.slides[0].elements=validElements([{kind:'text',text:'Ручной объект',x:10,y:15,w:40,h:15,font:24,color:'#ffffff'}]);changed();window.before=JSON.stringify(project)}""")
    page.click('#smartDesign')
    assert 'защищено: 1' in page.locator('#designSummary').inner_text()
    page.click('#designApply')
    assert page.evaluate("JSON.stringify(project.slides[0].elements)===JSON.stringify(JSON.parse(window.before).slides[0].elements)")
    assert page.evaluate("project.slides[0].theme.id===JSON.parse(window.before).theme.id")
    page.click('#undo')
    assert page.evaluate('JSON.stringify(project)===window.before')
    assert not errors,errors
    b.close()
    print('PASS: filtered review, original slide navigation, non-destructive inspection, protected manual elements, undo')
