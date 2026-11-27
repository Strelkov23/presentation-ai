"""Read-only quality report detects all slides and protects editor state."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import re
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    result=p.evaluate("""()=>{const before=JSON.stringify(project);const t=themes[0];const deck=validate({theme:t,slides:[{...blank(),heading:'Доклад',layout:'title'},{...blank(),heading:'Результаты',body:Array.from({length:9},(_,i)=>'Тезис '+i).join('\\n')},{...blank(),heading:'Редактируемый слайд',layout:'free',elements:[{kind:'text',x:10,y:20,w:40,h:15,text:'Первый текст',color:t.fg},{kind:'text',x:15,y:25,w:40,h:15,text:'Второй текст',color:t.fg}]}]});const a=presentationQualityReport(deck);return {a,unchanged:before===JSON.stringify(project)}}""")
    assert result['unchanged']
    a=result['a']
    assert a['total']==3 and a['flagged']>=2,a
    assert any('Более 8 тезисов' in w for w in a['slides'][1]['warnings']),a
    assert 'Возможное наложение текстовых блоков' in a['slides'][2]['warnings'],a
    p.click('#deckReviewOpen')
    with p.expect_download() as downloaded:
        p.click('#deckReviewDownload')
    assert downloaded.value.suggested_filename.endswith('-quality.json')
    b.close()
    print('PASS: full-deck audit, per-slide warnings, read-only report, JSON export')
