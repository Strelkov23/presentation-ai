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
    browser.close()
    print('PASS: dense card layouts, content preservation, and infographic rhythm')
