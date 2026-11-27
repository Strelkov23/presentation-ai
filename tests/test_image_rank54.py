from pathlib import Path
from playwright.sync_api import sync_playwright
import re
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
    results=page.evaluate('''()=>{const asset=(id,name,tags)=>({id,name,tags}),slide=(heading,body)=>({heading,body}),rank=(h,b,a)=>creationLibraryRank(slide(h,b),a),factory=asset('factory','Завод','промышленность оборудование завод'),forest=asset('forest','Лес','деревья природа'),clone=asset('clone','Промышленное фото','промышленность оборудование завод');return [rank('Промышленное оборудование','Завод выпускает продукцию',[factory,forest]),rank('Промышленное оборудование','Завод выпускает продукцию',[factory,clone]),rank('Исследование','Результаты анализа данных',[asset('generic','Исследование','результаты анализ данные')]),rank('История','Завод оборудование',[factory]),rank('Промышленность','Промышленный выпуск промышленного предприятия',[asset('one','Фото','промышленность')]),rank('Завод','Описание объекта',[factory]),rank('2024','2024 2025',[asset('num','2024','2025')])]}''')
    assert results[0]['choice']['a']['id']=='factory' and 'Совпадения' in results[0]['reason']
    assert results[1]['choice'] is None and 'равноценных' in results[1]['reason'],results[1]
    assert all(results[i]['choice'] is None for i in [2,3,4,6]),results
    assert results[5]['choice']['a']['id']=='factory'
    assert not errors,errors;browser.close();print('PASS: heading priority, ambiguity, generic/numeric words, distinct matches, exact title, explanations')
