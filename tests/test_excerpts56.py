from pathlib import Path
from playwright.sync_api import sync_playwright
import re
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
    material='## Методология\nМетод исследования описан в исходной статье.\n## Результаты\n'+'В данной статье рассматриваются общие вопросы исследуемого объекта.\n'*9+'Установлено, что выпуск продукции увеличился на 12 процентов.\n## Выводы\nНеобходимо учитывать ограничения измерений.'
    r=page.evaluate('m=>extractiveDeck("Выпуск продукции",m,4)',material)
    assert r['sectionsUsed']==r['sectionsTotal']==3
    assert '12 процентов' in r['deck'][2]['body'],r
    assert r['used']<r['total']
    assert all(v in material for s in r['deck'][1:] for v in s['body'].splitlines())
    r=page.evaluate('''()=>extractiveDeck('Доклад','[Источник: Отчёт.pdf]\\n[Страница 1]\\n## Результаты\\nПервый результат исследования.\\n[Страница 2]\\nВторой результат исследования.',5)''')
    assert len(r['deck'])==3 and 'Страница 1' in r['deck'][1]['source'] and 'Страница 2' in r['deck'][2]['source'],r
    assert not errors,errors;b.close();print('PASS: ranked excerpts, section coverage, source separation and exact selected text')
