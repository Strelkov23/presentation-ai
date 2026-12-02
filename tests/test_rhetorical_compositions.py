"""Explicit comparison and takeaway layouts must preserve all visible fields."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    checks=p.evaluate(r"""()=>{
      const theme=validTheme(themes.find(t=>t.id==='system-journal')||themes[0]);
      const source={...blank(),layout:'body',heading:'Сравнение моделей',
        body:'Модель А: выпуск 120 тонн.\nМодель Б: выпуск 150 тонн.',
        kicker:'Анализ',notes:'Исходные заметки',source:'Исходный отчёт',theme};
      const columns=window.rhetoricalComposition(source,theme,1,0);
      const rows=window.rhetoricalComposition(source,theme,1,1);
      const peers=columns?.elements.filter(o=>o.kind==='text'&&source.body.split('\n').includes(o.text))||[];
      const conclusion={...source,heading:'Ключевой вывод',
        body:'Вывод: результаты различаются.\nУчитывайте исходные условия.'};
      const featured=window.rhetoricalComposition(conclusion,theme,2,0);
      const side=window.rhetoricalComposition(conclusion,theme,2,1);
      const preserved=next=>!!next&&['body','heading','notes','source','kicker'].every(k=>next[k]===source[k]);
      const auto=finishNewDeck(validate({theme,slides:[{...blank(),layout:'title',heading:'Исследование',body:'',theme},source]}),2,true);
      return {
        comparison:window.rhetoricalRole(source)==='comparison',
        equal:peers.length===2&&peers[0].font===peers[1].font&&peers[0].w===peers[1].w&&peers.every(o=>!o.bold),
        columns:preserved(columns)&&window.isSafeVisualTransformation(source,columns,1),
        rows:preserved(rows)&&window.isSafeVisualTransformation(source,rows,1),
        distinct:!!columns&&!!rows&&JSON.stringify(columns.elements)!==JSON.stringify(rows.elements),
        takeaway:!!featured&&featured.elements.some(o=>o.text==='Вывод: результаты различаются.'&&o.bold),
        alternate:!!featured&&!!side&&['heading','body','notes','source','kicker'].every(k=>side[k]===conclusion[k])&&
          window.isSafeVisualTransformation(conclusion,side,2)&&
          side.elements.some(o=>o.text==='Вывод: результаты различаются.'&&o.bold&&o.w<50)&&
          side.elements.some(o=>o.text==='Учитывайте исходные условия.'&&o.x>50)&&
          JSON.stringify(featured.elements)!==JSON.stringify(side.elements),
        alternateCatalog:window.slideCompositionOptions(conclusion,2,theme,{catalog:true}).some(v=>v.label==='Главный вывод · боковой акцент'),
        notInferred:window.rhetoricalRole({...conclusion,body:'Первый факт\nВторой факт'})==='',
        table:window.rhetoricalRole({...source,body:'А | 120\nБ | 150'})==='',
        sequence:window.rhetoricalRole({...source,body:'1. Первый этап\n2. Второй этап'})==='',
        catalog:window.slideCompositionOptions(source,1,theme,{catalog:true}).some(v=>v.label==='Равноправное сравнение · карточки'),
        auto:!!auto&&preserved(auto.deck.slides[1])
      };
    }""")
    assert all(checks.values()),checks
    browser.close()
    print('PASS: explicit comparison geometry, rhetorical priority and lossless content')
