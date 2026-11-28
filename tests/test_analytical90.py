"""Structured scientific and economic layouts: preserve every explicitly supplied field."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
import re, io, base64
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
cases=[
 ('Структура затрат','Общие затраты: 120 млн руб.\nПостоянные: 40 млн руб.\nПеременные: 80 млн руб.'),
 ('Пробел в исследованиях','Что известно: Обзор литературы\nЧто не изучено: Малые предприятия\nВопрос: Влияние масштаба'),
 ('Проверка гипотезы','Гипотеза: Снижение затрат\nУсловия проверки: Контрольная группа\nНаблюдения: Данных пока нет'),
 ('Паспорт проекта','Цель: Сбор данных\nСрок: 90 дней\nРезультат: Реестр'),
 ('Анализ чувствительности','Параметр: Цена\nДиапазон: 10–20 руб.\nЭффект: Требует расчёта'),
]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1440,'height':1000})
    errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(html)
    r=page.evaluate("""cases=>{const t=validTheme({bg:'#f4f7fb',fg:'#182b48',ac:'#176b93',font:'Arial'});const slides=cases.map(([heading,body])=>({...blank(),heading,body,notes:'Проверить предпосылки',source:'Условный пример'}));const r=finishNewDeck({theme:t,slides},slides.length,true);project=r.deck;selected=0;changed();return r}""",cases)
    assert 'научных и экономических макетов 5,' in r['report'],r['report']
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
    print('PASS: five structured layouts, complete original text, native PPTX, no fabricated missing fields')
