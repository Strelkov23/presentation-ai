"""Conservative source-list expansion and provenance tests."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
    page.set_content(editor_html())
    examples = [
        ('Проект приложения «Читаем»', ['список книг', 'заметки', 'напоминания', 'поиск по личной библиотеке']),
        ('Условный фестиваль «Мост»', ['мастерская керамики', 'музыкальная сцена', 'выставка фотографий', 'открытая встреча участников']),
    ]
    for label, entries in examples:
        material = label + ': ' + ', '.join(entries) + '.'
        result = page.evaluate('m=>extractiveDeck("Доклад",m,5,{distribute:true})', material)
        assert result['actual'] == 5 and result['shortfall'] == 0, result
        assert result['used'] == 4 and result['shortened'] == 0, result
        assert [s['body'] for s in result['deck'][1:]] == entries, result
        assert all(s['kicker'] == label and material in s['notes'] for s in result['deck'][1:]), result
        ordinary = page.evaluate('m=>extractiveDeck("Доклад",m,5)', material)
        assert ordinary['actual'] == 2 and ordinary['deck'][1]['body'] == material, ordinary
    for material in [
        'Проект: данные, выводы, но не результаты.',
        'Проект: бюджет 3, срок 5, группа 7.',
        'Проект: анализ, расчёт или оценка, отчёт.',
        'Метод: первый этап, второй этап, третий этап.',
        'Проект: данные, данные, результаты.',
    ]:
        assert page.evaluate('m=>explicitMaterialList(m)', material) is None, material
    browser.close()
    print('PASS: contextual list expansion, complete source notes and conservative exclusions')
