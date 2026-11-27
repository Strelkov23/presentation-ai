from pathlib import Path
from playwright.sync_api import sync_playwright
import re
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content(html)
    assert page.evaluate("""()=>materialSentenceParts('По данным В. И. Ленина и проф. Иванова выпуск вырос. Затем темп снизился.')""")==['По данным В. И. Ленина и проф. Иванова выпуск вырос.','Затем темп снизился.']
    assert page.evaluate("""()=>materialSentenceParts('Метод: использован баланс. Расчёт проверен.').length""")==1
    assert page.evaluate("""()=>meaningfulMaterialPart('ВВП +3%')&&!meaningfulMaterialPart('2025')""")
    assert page.evaluate("""()=>materialHeading('2.1 Межотраслевые связи','2.1 Межотраслевые связи').heading&&!materialHeading('1. Рассмотреть варианты','1. Рассмотреть варианты').heading""")
    r=page.evaluate("""m=>extractiveDeck('Доклад',m,6)""",'[Источник: Отчёт.pdf]\n[Страница 1]\nIntroduction\nВВП +3%\n[Страница 2]\n2.1 Межотраслевые связи\nВыпуск вырос на 12 процентов.\nReferences\nЛитература, которую нельзя включать.')
    assert r['sectionsTotal']==2 and len(r['deck'])==3
    assert 'Страница 1' in r['deck'][1]['source'] and 'Страница 2' in r['deck'][2]['source']
    assert all('нельзя' not in s['body'] for s in r['deck'])
    assert not errors,errors
    b.close()
    print('PASS: document section recognition, abbreviations, short metrics and provenance')
