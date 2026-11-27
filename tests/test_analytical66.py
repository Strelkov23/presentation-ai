"""Structured scientific and economic layouts: preserve every explicitly supplied field."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
import re, io, base64
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
cases=[
 ('Методология исследования','Объект: Предприятия\nМетод: Сравнение\nДанные: Отчётность'),
 ('Инвестиционный анализ','Затраты: 120 млн руб.\nЭффект: 30 млн руб. в год\nСрок окупаемости: 4 года'),
 ('Экономическая политика','Проблема: Дефицит\nИнструмент: Резерв\nОжидаемый эффект: Снижение риска'),
 ('Межотраслевой анализ','Прямые затраты: Матрица A\nКонечный спрос: Вектор Y\nВаловой выпуск: Вектор X'),
 ('Качество данных','Источник: Отчётность\nПериод: 2025 год\nМетодика: Сплошной учёт\nОграничения: Неполные сведения'),
 ('SWOT-анализ','Сильные стороны: Опыт\nСлабые стороны: Издержки\nВозможности: Новый рынок\nУгрозы: Конкуренция'),
]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1440,'height':1000})
    errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(html)
    r=page.evaluate("""cases=>{const t=validTheme({bg:'#f4f7fb',fg:'#182b48',ac:'#176b93',font:'Arial'});const slides=cases.map(([heading,body])=>({...blank(),heading,body,notes:'Проверить предпосылки',source:'Условный пример'}));const r=finishNewDeck({theme:t,slides},slides.length,true);project=r.deck;selected=0;changed();return r}""",cases)
    assert 'научных и экономических макетов 6,' in r['report'],r['report']
    assert not r['imageCandidates']
    raw=base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'))
    ppt=Presentation(io.BytesIO(raw))
    for (heading,body),s,p in zip(cases,r['deck']['slides'],ppt.slides):
        assert s['body']==body and s['heading']==heading and s['layout']=='free'
        assert s['source']=='Условный пример' and s['notes']=='Проверить предпосылки'
        visible=[o['text'] for o in s['elements'] if o['kind']=='text' and not o['hidden']]
        exported=[getattr(sh,'text','') for sh in p.shapes]
        for row in body.splitlines():
            label,value=row.split(': ',1)
            assert label+':' in visible and value in visible
            assert label+':' in exported and value in exported
    assert page.evaluate("""()=>finishNewDeck({theme:project.theme,slides:[{...blank(),heading:'SWOT-анализ',body:'Сильные стороны: Опыт\\nСлабые стороны: Издержки\\nВозможности: Новый рынок'}]},1,true).report.includes('научных и экономических макетов 0,')""")
    assert not errors,errors
    b.close()
    print('PASS: six structured layouts, complete original text, native PPTX, no fabricated missing fields')
