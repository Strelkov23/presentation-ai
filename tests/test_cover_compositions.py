"""Native cover alternatives preserve the source text and editability."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    checks=p.evaluate(r"""()=>{
      const theme=validTheme(themes.find(t=>t.id==='system-journal')||themes[0]);
      const source={...blank(),layout:'title',heading:'Исследование экономической динамики',
        body:'Сравнение подходов и результатов',kicker:'Научный доклад',
        notes:'Исходные заметки',source:'Исходный отчёт',theme};
      const options=[0,1,2].map(v=>window.coverComposition(source,theme,0,v));
      const fields=['heading','body','notes','source','kicker'];
      const preserve=o=>!!o&&o.cover&&o.layout==='free'&&fields.every(k=>o[k]===source[k])&&
        ['heading','body','source','kicker'].every(k=>o.elements.some(e=>e.kind==='text'&&e.text===source[k]));
      const long={...source,heading:'Институциональные особенности экономического развития и сравнительный анализ методов оценки производственных результатов'};
      const candidates=window.coverOptions(long,theme,0);
      // An explicit per-slide theme is deliberately protected. Test auto
      // design using an inherited theme, and verify protection separately.
      const automatic=finishNewDeck(validate({theme,slides:[{...long,theme:null}]}),1,true).deck.slides[0];
      const protectedSlide=finishNewDeck(validate({theme,slides:[long]}),1,true).deck.slides[0];
      const size=o=>o.elements.find(e=>e.kind==='text'&&e.text===long.heading)?.font||0;
      return {
        all:options.every(preserve),
        safe:options.every(o=>o&&window.isSafeVisualTransformation(source,o,0)),
        distinct:new Set(options.filter(Boolean).map(o=>JSON.stringify(o.elements))).size===3,
        longTitle:candidates.length>0&&automatic.heading===long.heading&&automatic.notes===long.notes,
        size:size(automatic)>=Math.max(...candidates.map(o=>size(o.slide))),
        noSubtitle:!!window.coverComposition({...source,body:''},theme,0,0),
        protected:window.coverComposition({...source,image:'photo'},theme,0,0)===null&&protectedSlide.layout==='title'&&protectedSlide.theme.id===theme.id,
        catalog:window.slideCompositionOptions(source,0,theme,{catalog:true}).some(v=>v.label==='Широкая типографика')
      };
    }""")
    assert all(checks.values()),checks
    browser.close()
    print('PASS: native covers, title readability, source preservation and catalog')
