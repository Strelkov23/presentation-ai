from pathlib import Path
import re
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
html = re.sub(r'<script src="([^"]+)"></script>', lambda m: '<script>' + (ROOT / m[1]).read_text().replace('</script', '<\\/script') + '</script>', (ROOT / 'index.html').read_text())
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
    page.set_content(html)
    result = page.evaluate("""() => {
      const body='Ёлки растут в лесах умеренного пояса';
      const make=(heading,body)=>({...blank(),layout:'body',heading,body});
      const free={...make('Другой заголовок','Старые сведения'),layout:'free',elements:validElements([
        {kind:'text',text:body,x:10,y:30,w:80,h:20,color:'#111111',font:25},
        {kind:'text',text:'Скрытые сведения',x:10,y:60,w:80,h:15,hidden:true}
      ])};
      project=validate({theme:themes[0],slides:[
        {...make('Тема',body),layout:'title'},
        make('Природная среда',body),make('Природная среда!',body.replace('Ё','Е')+'.'),
        free,make('Другой показатель','Темпы изменения объема производства составили +5% за год.'),
        make('Снижение выпуска','Темпы изменения объема производства составили -5% за год.')
      ]});
      selected=0;refresh();window.beforeReview=JSON.stringify(project);
      return presentationQualityReport(project).content;
    }""")
    assert result['repeated_text']==[[2,3,4]], result
    assert result['repeated_headings']==[[2,3]], result
    page.click('#deckReviewOpen')
    page.check('#deckReviewRepeated')
    assert page.locator('#deckReviewGrid [data-review-index]').count()==3
    page.fill('#deckReviewSearch','елки')
    assert page.locator('#deckReviewGrid [data-review-index]').count()==3
    page.fill('#deckReviewSearch','Старые сведения')
    assert page.locator('#deckReviewGrid [data-review-index]').count()==0
    page.fill('#deckReviewSearch','')
    page.locator('#deckReviewGrid [data-review-index="3"]').click()
    assert page.evaluate('selected===3 && JSON.stringify(project)===beforeReview')
    browser.close()
    print('PASS: repeat diagnostics, signed values, visible-text search and read-only navigation')
