from pathlib import Path
import re
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(html)
    result=page.evaluate("""() => {
      const cases=[['Административно-правовой статус гражданина','auto','state'],['Marine ecosystems','auto','ocean'],['Artificial intelligence','auto','tech'],['Космос и галактики','auto','future'],['Колесо','auto','minimal']];
      const matches=cases.every(([topic,genre,id])=>recommendGenTheme(topic,genre).id===id);
      fillGenThemes();
      document.getElementById('topic').value='Музыка и театр';
      document.getElementById('genTheme').value='auto-topic';
      document.getElementById('genArt').value='auto';
      updateGenTheme();
      const initial=generatedTheme();
      const reason=document.getElementById('genThemeReason').textContent;
      const button=document.querySelector('#genThemeSuggestions button');
      const available=!!button;
      if(button)button.click();
      const chosen=document.getElementById('genTheme').value;
      document.getElementById('genArt').value='minimal';
      const manual=generatedTheme().art;
      return {matches,initial:initial.id,reason,available,chosen,manual};
    }""")
    assert result['matches'] and result['initial']=='editorial',result
    assert result['available'] and result['chosen']!='auto-topic' and result['manual']=='minimal',result
    assert 'признаки темы' in result['reason'],result
    browser.close()
    print('PASS: multilingual palette selection, alternatives and manual composition override')
