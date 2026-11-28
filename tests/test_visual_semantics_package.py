from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    result=page.evaluate("""() => {
      const cases=[
        ['Хронология','2024 — Начало исследования\\n2025 — Завершение исследования','timeline'],
        ['Тема','2024 г. — Открытие\\n2025 г. — Развитие','timeline'],
        ['Результаты','1200 — посетителей\\n1800 — посетителей','cards'],
        ['Динамика','2024 — 12 млн рублей\\n2025 — 15 млн рублей','cards'],
        ['Хронология','2025 — Начало\\n2024 — Конец','cards'],
        ['Процесс','1. Сбор данных\\n2. Анализ','process'],
        ['Инструкция','Шаг 1: Подготовка\\nШаг 2: Работа','process'],
        ['Причины','1. Цена\\n2. Качество','cards'],
        ['Timeline','2020 — Launch\\n2021 — Review','timeline'],
        ['Workflow','Step 1: Prepare\\nStep 2: Review','process'],
        ['Тема','Среда: лес\\nПитание: ягоды','labelled'],
        ['Показатели','2024 | 20\\n2025 | 40',null]
      ];
      return cases.map(([heading,body,expected])=>{
        const s={...blank(),layout:'body',heading,body,source:'Материал',notes:'Доклад'};
        const before=JSON.stringify(s),actual=classifyAutoVisual(s);
        const opts=autoVisualOptions(s,themes[0]);
        return {heading,expected,actual,unchanged:JSON.stringify(s)===before,
          noArrows:actual!=='cards'||opts.every(o=>!o.slide.elements.some(e=>e.kind==='rightArrow')),
          intact:opts.every(o=>['heading','body','notes','source'].every(k=>o.slide[k]===s[k]))};
      });
    }""")
    assert all(r['actual']==r['expected'] and r['unchanged'] and r['noArrows'] and r['intact'] for r in result),result
    browser.close()
    print('PASS: conservative chronological and process classification')
