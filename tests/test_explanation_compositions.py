"""Explanation layouts retain the literal labelled claims and original metadata."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    checks=p.evaluate(r"""()=>{
      const theme=validTheme(themes.find(t=>t.id==='system-journal')||themes[0]);
      const source={...blank(),layout:'body',heading:'Механизм работы',
        body:'Вход: сырьё.\nПроцесс: обработка.\nВыход: 120 тонн продукции.',
        kicker:'Производство',source:'Исходный отчёт',notes:'Заметки докладчика',theme};
      const make=(heading,body)=>({...source,heading,body});
      const columns=window.explanationComposition(source,theme,1,0);
      const rows=window.explanationComposition(source,theme,1,1);
      const preserved=next=>!!next&&['body','heading','notes','source','kicker'].every(k=>next[k]===source[k])&&
        source.body.split('\n').every(v=>next.elements.some(o=>o.kind==='text'&&o.text===v));
      const patterns=[
        make('Причины и последствия','Причина: рост затрат.\nСледствие: снижение прибыли.'),
        make('Что такое баланс','Определение: сопоставление.\nПример: учёт ресурсов.'),
        make('Вопрос и ответ','Вопрос: как проверить?\nОтвет: сопоставить данные.'),
        make('Проблема и решение','Проблема: дефицит данных.\nРешение: сверка отчётов.')
      ];
      return {
        role:window.explanationPattern(source)?.role==='mechanism',
        columns:preserved(columns)&&window.isSafeVisualTransformation(source,columns,1),
        rows:preserved(rows)&&window.isSafeVisualTransformation(source,rows,1),
        distinct:!!columns&&!!rows&&JSON.stringify(columns.elements)!==JSON.stringify(rows.elements),
        patterns:patterns.every(s=>{const next=window.explanationComposition(s,theme,1);return !!next&&window.isSafeVisualTransformation(s,next,1)}),
        ordinary:window.explanationPattern({...source,body:'Сырьё\nОбработка\nПродукция'})===null,
        order:window.explanationPattern({...source,body:'Выход: продукция\nВход: сырьё\nПроцесс: обработка'})===null,
        table:window.explanationPattern({...source,body:'Вход: сырьё | 120\nПроцесс: обработка\nВыход: продукция'})===null,
        protected:window.explanationPattern({...source,image:'image'})===null,
        catalog:window.slideCompositionOptions(source,1,theme,{catalog:true}).some(v=>v.label==='Механизм · вход, процесс, выход')
      };
    }""")
    assert all(checks.values()),checks
    browser.close()
    print('PASS: explanation roles, native layouts and literal claims')
