from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
import base64, io, re
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
    phrase='Метод исследования описан в исходной статье.'
    long='Установлено, что '+('сопоставление показателей за одинаковый период и проверка условий измерения, '*7)+'не доказывает причинной связи.'
    material='[Источник: Отчёт.pdf]\n[Страница 1]\n## Результаты\n'+phrase+'\n'+phrase+'\n'+long+'\n[Страница 2]\n'+phrase
    r=page.evaluate('m=>extractiveDeck("Доклад",m,8)',material)
    assert r['duplicates']==1 and r['total']==4 and r['used']==3 and r['shortened']==1,r
    assert len(r['deck'])==4 and r['deck'][1]['body']==phrase and r['deck'][3]['body']==phrase
    assert 'Страница 1' in r['deck'][1]['source'] and 'Страница 2' in r['deck'][3]['source']
    assert r['deck'][2]['body'].endswith('… [полный фрагмент в заметках]') and long in r['deck'][2]['notes']
    assert page.evaluate('''()=>materialSentenceParts('В докладе И. Иванов описал метод. Результат проверен.')''')==['В докладе И. Иванов описал метод.','Результат проверен.']
    assert page.evaluate('''()=>materialSentenceParts('Тезис: Выпуск вырос. Сравнение подтверждает.')''')==['Тезис: Выпуск вырос. Сравнение подтверждает.']
    parsed=page.evaluate('''()=>extractiveDeck('Доклад','Introduction\\nВВП +3%\\n2.1 Межотраслевые связи\\nВыпуск вырос на 12 процентов.\\nReferences\\nЛитература, которую нельзя включать.',6)''')
    assert parsed['sectionsTotal']==2 and parsed['deck'][1]['body']=='ВВП +3%' and 'нельзя' not in str(parsed)
    mid='В исследовании '+('учитывались различные условия измерения, '*5)+'а выводы ограничены выборкой.'
    assert 180<len(mid)<=325
    assert page.evaluate('v=>extractiveDeck("Доклад",v,3).deck[1].body',mid)==mid
    page.evaluate('''r=>{project=finishNewDeck({theme:themes[0],slides:r.deck},8,true).deck;selected=0;changed()}''',r)
    raw=base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'));pr=Presentation(io.BytesIO(raw))
    assert any(long in sl.notes_slide.notes_text_frame.text for sl in pr.slides)
    assert not errors,errors;b.close();print('PASS: exact duplicates, page attribution, complete medium sentences, full long passage in PPTX notes, explicit shortening, abbreviations')
