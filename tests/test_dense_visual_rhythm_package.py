from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    result=page.evaluate("""() => {
      const t=themes[0], slides=[5,6].map(n=>({...blank(),heading:'Признаки городской среды',body:Array.from({length:n},(_,i)=>'Тезис '+(i+1)).join('\\n'),notes:'Доклад',source:'Учебный материал'}));
      const options=slides.map(s=>autoVisualOptions(s,t));
      const valid=options.every((opts,i)=>opts.length>=2&&opts.every(o=>o.slide.body===slides[i].body&&o.slide.source===slides[i].source&&o.slide.notes===slides[i].notes&&lines(slides[i].body).every(v=>o.slide.elements.some(e=>e.kind==='text'&&e.text===v))&&isSafeVisualTransformation(slides[i],o.slide)));
      const usage=new Map(),sequence=[];let last='';
      for(let i=0;i<2;i++){
        const option=rankedAutoVisualCandidate(slides[1],t,false,usage,last,'varied');
        if(!option)break;
        last=option.styleKey;sequence.push(last);usage.set(last,(usage.get(last)||0)+1);
      }
      const steps={...blank(),heading:'Этапы',body:'1. Первый\\n2. Второй\\n3. Третий\\n4. Четвёртый\\n5. Пятый'};
      return {counts:options.map(o=>o.length),valid,alternation:new Set(sequence).size===2,sequenceProtected:classifyAutoVisual(steps)===null};
    }""")
    assert result['valid'] and result['alternation'] and result['sequenceProtected'],result
    metrics=page.evaluate(r"""()=>{
      const t=themes[0],source={...blank(),heading:'Показатели предприятия',body:'Выручка: 12,5 млн ₽\nРост: +8%\nИзменение: −2 п. п.',source:'Учебные данные',notes:'Исходные значения'};
      const variants=autoVisualOptions(source,t);
      const explicit=variants.filter(v=>v.styleKey!=='metrics:classic');
      const values=['12,5 млн ₽','+8%','−2 п. п.'];
      const preserve=explicit.every(v=>{
        const text=v.slide.elements.filter(e=>e.kind==='text');
        const nums=values.map(n=>text.find(e=>e.text===n));
        return nums.every(e=>e&&e.bold&&e.font>=19)&&new Set(nums.map(e=>e.font)).size===1&&
          isSafeVisualTransformation(source,v.slide)&&v.slide.body===source.body&&
          v.slide.notes===source.notes&&v.slide.source===source.source;
      });
      const classify=body=>classifyAutoVisual({...source,body});
      return {type:classifyAutoVisual(source),explicit:explicit.length,valid:preserve,
        range:classify('Выручка: 10–20 млн ₽\nРост: 8%'),
        prose:classify('Выручка: около 10 млн ₽\nРост: 8%'),
        table:classify('Выручка | 12\nРост | 8'),
        automatic:rankedAutoVisualCandidate(source,t,true)?.styleKey?.startsWith('metrics:')===true};
    }""")
    assert metrics['type']=='metrics' and metrics['explicit']>=1 and metrics['valid'] and metrics['automatic'],metrics
    assert metrics['range']=='labelled' and metrics['prose']=='labelled' and metrics['table'] is None,metrics
    flow=page.evaluate(r"""()=>{
      const s={...blank(),heading:'Факторы производства',
        body:'Сырьё и материалы\nДлинное объяснение роли ресурсов в хозяйственном процессе\nТехнологии\nУсловия применения производственных методов и ограничения\nОрганизация труда',
        notes:'Доклад',source:'Учебный материал'};
      const options=autoVisualOptions(s,themes[0]),flow=options.find(o=>o.styleKey==='cards:flow');
      const cards=flow?.slide.elements.filter(e=>e.kind==='roundRect')||[];
      return {present:!!flow,valid:!!flow&&isSafeVisualTransformation(s,flow.slide),
        preserved:!!flow&&['heading','body','notes','source'].every(k=>s[k]===flow.slide[k]),
        unequalWidths:cards.length===5&&cards[1].w>cards[0].w,
        visible:!!flow&&lines(s.body).every(v=>flow.slide.elements.some(e=>e.kind==='text'&&e.text===v))};
    }""")
    assert all(flow.values()),flow
    browser.close()
    print('PASS: dense card layouts, content preservation, wrapping and infographic rhythm')
