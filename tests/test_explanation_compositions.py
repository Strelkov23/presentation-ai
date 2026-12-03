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
      const research=[
        ['Исследовательский вопрос','Вопрос: как меняются затраты?\nЦель: сравнение периодов.\nМетод: анализ отчётов.','researchframe'],
        ['Результаты исследования','Результат: 120 тонн.\nИнтерпретация: рост выпуска.\nОграничение: один период.','findings'],
        ['Научная дискуссия','Позиция: метод применим.\nКонтраргумент: мало данных.\nОтвет: нужна сверка.','debate'],
        ['Воспроизводимость','Данные: открытая таблица.\nПроцедура: расчёт долей.\nПроверка: повторный расчёт.','replication']
      ];
      const scientific=research.every(([heading,body,role])=>{
        const s=make(heading,body),a=window.explanationComposition(s,theme,1,0),b=window.explanationComposition(s,theme,1,1);
        return window.explanationPattern(s)?.role===role&&!!a&&!!b&&JSON.stringify(a.elements)!==JSON.stringify(b.elements)&&
         [a,b].every(n=>window.isSafeVisualTransformation(s,n,1)&&['heading','body','notes','source','kicker'].every(k=>n[k]===s[k])&&body.split('\n').every(v=>n.elements.some(o=>o.kind==='text'&&o.text===v)));
      });
      return {
        scientific,
        scientificMissing:window.explanationPattern(make('Результаты исследования','Результат: рост.\nИнтерпретация: изменение.'))===null,
        scientificDuplicate:window.explanationPattern(make('Результаты исследования','Результат: рост.\nРезультат: изменение.\nОграничение: данные.'))===null,
        scientificUnrelated:window.explanationPattern(make('Общие сведения',research[0][1]))===null,
        role:window.explanationPattern(source)?.role==='mechanism',
        columns:preserved(columns)&&window.isSafeVisualTransformation(source,columns,1),
        rows:preserved(rows)&&window.isSafeVisualTransformation(source,rows,1),
        distinct:!!columns&&!!rows&&JSON.stringify(columns.elements)!==JSON.stringify(rows.elements),
        patterns:patterns.every(s=>{const next=window.explanationComposition(s,theme,1);return !!next&&window.isSafeVisualTransformation(s,next,1)}),
        pairedVariants:patterns.slice(1).every(s=>{
          const a=window.explanationComposition(s,theme,1,0),b=window.explanationComposition(s,theme,1,1);
          if(!a||!b)return false;
          const fields=s.body.split('\n'),positions=n=>fields.map(v=>n.elements.find(o=>o.kind==='text'&&o.text===v));
          const [left,right]=positions(a),[top,bottom]=positions(b);
          return !!left&&!!right&&!!top&&!!bottom&&left.x<right.x&&left.y===right.y&&top.x===bottom.x&&top.y<bottom.y&&
            [a,b].every(n=>window.isSafeVisualTransformation(s,n,1)&&['heading','body','notes','source','kicker'].every(k=>n[k]===s[k]))&&
            window.slideCompositionOptions(s,1,theme,{catalog:true}).some(v=>v.label===window.explanationPattern(s).label+' · строки');
        }),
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
