"""Bundled layout catalog: genuine geometry diversity and native PowerPoint."""
import base64, io
from playwright.sync_api import sync_playwright
from pptx import Presentation
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    result=page.evaluate(r"""()=>{
      const api=PresentationTemplateGeometry,t=themes[0],bank=api.builtInLayouts();
      const rows=['Леса и реки','Климат и почва','Животные и растения','Качество воды','Охрана природы','Ресурсы региона'];
      const source=n=>({...blank(),heading:'Природная среда',body:rows.slice(0,n).join('\n'),source:'Учебный материал',notes:'Доклад'});
      const all=[],counts=[];
      for(let n=1;n<=6;n++){
        const s=source(n),options=api.candidates(s,t,bank);
        const geometry=x=>JSON.stringify(x.next.elements.filter(e=>e.kind==='text').map(e=>[e.x,e.y,e.w,e.h]));
        counts.push({n,valid:options.length,unique:new Set(options.map(geometry)).size,
          additional:options.filter(x=>/^(Заголовок справа|Вертикальная редакционная колонка|Боковой заголовок|Главный тезис)/.test(x.label)).length,
          intact:options.every(x=>isSafeVisualTransformation(s,x.next)&&x.next.notes===s.notes)});
        all.push(...options.map(x=>x.next));
      }
      const geometry=x=>JSON.stringify([x.heading,...x.body].map(e=>[e.x,e.y,e.w,e.h]));
      const bad={...source(2),body:'1. Первый\n2. Второй'};
      const manual=slideCompositionOptions(source(2),0,t);
      const old=JSON.stringify(project),deck=validate({theme:t,slides:[source(2),{...source(3),heading:'Природные условия'}]});
      document.getElementById('genIcons').checked=false;
      const generated=finishNewDeck(deck,2,true,{rhythm:'varied'});
      return {counts,defined:bank.length,distinct:new Set(bank.map(geometry)).size,all,
          structured:api.candidates(bad,t,bank).length===0,manual:manual.some(x=>x.label.startsWith('Карточная сетка')),
          builtInCount:generated.builtInCount,unchanged:JSON.stringify(project)===old,
          retained:generated.deck.slides.every((s,i)=>s.body===deck.slides[i].body&&s.source===deck.slides[i].source)};
    }""")
    assert result['defined']==30 and result['distinct']==30,result
    assert all(c['valid']>=3 and c['unique']>=3 and c['intact'] for c in result['counts']),result['counts']
    assert all(c['additional']>=1 for c in result['counts']),result['counts']
    assert result['structured'] and result['manual'] and result['unchanged'] and result['retained'] and result['builtInCount']>=1,result
    rhythm=page.evaluate("""()=>{
      const option=(id,x,color='black')=>({id,slide:{layout:'free',elements:[
        {kind:'text',text:'Тезис',x,y:20,w:20,h:30,color}
      ]}});
      const key=x=>JSON.stringify(['free',[x,20,20,30]]);
      const a=option('A',5),b=option('B',15),c=option('C',25),d=option('D',35);
      const alias=option('alias',5,'red');
      const usage=new Map([[key(5),1],[key(15),1],[key(25),1]]);
      const recent=[key(25),key(15),key(5)];
      let inspected=0;
      function* many(){for(let i=0;i<80;i++){inspected++;yield option(String(i),i*5)}}
      const crowded=new Map(Array.from({length:80},(_,i)=>[key(i*5),1]));
      const bounded=chooseRhythmicVisual(many(),crowded,[],'varied');
      return {
        balanced:chooseRhythmicVisual([b,a,d],usage,recent,'balanced').id,
        varied:chooseRhythmicVisual([a,b,c,d],usage,recent,'varied').id,
        calm:chooseRhythmicVisual([a,d],usage,recent,'calm').id,
        fallback:chooseRhythmicVisual([c,b,a,alias],usage,recent,'varied').id,
        noOptions:chooseRhythmicVisual([],usage,recent,'balanced')===null,
        inspected,bounded:bounded.id
      };
    }""")
    assert rhythm=={'balanced':'D','varied':'D','calm':'A','fallback':'A',
                   'noOptions':True,'inspected':rhythm['inspected'],'bounded':'0'},rhythm
    assert 12<=rhythm['inspected']<=37,rhythm
    semantic=page.evaluate(r"""()=>{
      const api=PresentationTemplateGeometry,t=themes[0];
      const slide=(heading,body)=>({...blank(),heading,body,notes:'Заметки',source:'Источник'});
      const comparison=slide('Сравнение методов','Первый подход\nВторой подход');
      const detailed=slide('Comparison of models','Краткая характеристика\n'+('Подробное объяснение метода '.repeat(5)).trim());
      const key=slide('Ключевой вывод','Главное наблюдение\nПодтверждающий факт');
      const dense=slide('Обзор','Краткое описание\n'+('Развёрнутое описание явления '.repeat(5)).trim());
      const neutral=slide('Общие сведения','Первый факт\nВторой факт');
      const numbered=slide('Сравнение этапов','1. Первый\n2. Второй');
      const ranks=s=>api.rankedBuiltInLayouts(s).map(v=>v.label.split(' · ')[0]);
      const applied=api.candidates(comparison,t,api.rankedBuiltInLayouts(comparison));
      return {comparison:ranks(comparison),detailed:ranks(detailed)[0],
        key:ranks(key)[0],dense:ranks(dense)[0],neutral:ranks(neutral)[0],
        unchanged:applied.length>0&&applied.every(v=>isSafeVisualTransformation(comparison,v.next)&&v.next.body===comparison.body&&v.next.notes===comparison.notes&&v.next.source===comparison.source),
        numbered:api.candidates(numbered,t,api.rankedBuiltInLayouts(numbered)).length,
        total:api.builtInLayouts().length};
    }""")
    assert semantic=={'comparison':['Карточная сетка','Редакционный список','Боковой заголовок'],
                     'detailed':'Редакционный список','key':'Главный тезис и детали',
                     'dense':'Редакционный список','neutral':'Карточная сетка',
                     'unchanged':True,'numbered':0,'total':30},semantic
    typography=page.evaluate(r"""()=>{
      const api=PresentationTemplateGeometry,t=themes[0],bank=api.builtInLayouts();
      const make=(heading,body)=>({...blank(),heading,body,notes:'Заметки',source:'Источник'});
      const compare=make('Сравнение методов','Метод A\nМетод B: более подробное описание');
      const featured=make('Ключевой вывод','Главное наблюдение\nПодтверждающий факт\nДополнительный факт');
      const choose=(s,label)=>api.candidates(s,t,bank.filter(v=>v.label===label))[0]?.next;
      const peers=choose(compare,'Карточная сетка · 2');
      const lead=choose(featured,'Главный тезис и детали · 3');
      const text=(s,v)=>s?.elements.find(e=>e.kind==='text'&&e.text===v);
      const body=(s,src)=>src.body.split('\n').map(v=>text(s,v));
      const p=body(peers,compare),f=body(lead,featured);
      const valid=(s,src)=>!!s&&isSafeVisualTransformation(src,s)&&s.source===src.source&&s.notes===src.notes;
      return {
        comparison:valid(peers,compare)&&p.every(Boolean)&&p[0].font===p[1].font&&p.every(e=>!e.bold&&e.font>=16),
        hierarchy:valid(lead,featured)&&f.every(Boolean)&&f[0].bold&&!f[1].bold&&!f[2].bold&&f[1].font===f[2].font&&f[0].font>=f[1].font,
        heading:!!peers&&!!lead&&text(peers,compare.heading).bold&&text(lead,featured.heading).bold&&p.every(e=>e.font<text(peers,compare.heading).font)
      };
    }""")
    assert typography=={'comparison':True,'hierarchy':True,'heading':True},typography
    slides=result['all']
    page.evaluate('(slides)=>{project=validate({theme:themes[0],slides});selected=0;changed()}',slides)
    ppt=Presentation(io.BytesIO(base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'))))
    assert len(ppt.slides)==len(slides)
    for s,exported in zip(slides,ppt.slides):
        values=[getattr(sh,'text','') for sh in exported.shapes]
        assert all(v in values for v in [s['heading'],s['source'],*s['body'].splitlines()]),values
    browser.close()
    print('PASS: 30 native catalog geometries, default composition selection, content and native PPTX')
