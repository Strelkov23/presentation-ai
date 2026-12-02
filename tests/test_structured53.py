from pathlib import Path
import base64, io, re
from playwright.sync_api import sync_playwright
from pptx import Presentation
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
cases=[('Гипотеза и проверка','Гипотеза: Сокращение потерь\nКритерий проверки: Сравнение выборок\nЧто опровергнет гипотезу: Отсутствие эффекта'),('Аргумент и доказательство','Тезис: Выпуск вырос\nДоказательство: Данные за период'),('Границы исследования','Допущения: Постоянные цены\nОграничения: Малая выборка\nЧто требует проверки: Состав выборки'),('Баланс ресурсов','Использование: 120 единиц\nРесурсы: 120 единиц'),('Сценарный анализ','Стресс: Снижение спроса\nБазовый: Спрос неизменен\nРост: Расширение спроса'),('Карта рисков','Риск: Сбой поставок\nПоследствия: Простой\nМеры: Резерв поставок')]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
    result=page.evaluate('''cases=>{const t=validTheme({bg:'#f4f7fb',fg:'#182b48',ac:'#176b93',font:'Arial'}); const slides=cases.map(([heading,body])=>({...blank(),heading,body,notes:'Проверка',source:'Условный пример'}));const r=finishNewDeck({theme:t,slides},slides.length,true);project=r.deck;selected=0;changed();return r}''',cases)
    print(result['report']);assert 'научных и экономических макетов 6,' in result['report']
    assert result['imageCandidates']==[]
    for (heading,body),s in zip(cases,result['deck']['slides']):
        assert s['body']==body and s['heading']==heading and s['notes']=='Проверка' and s['source']=='Условный пример'
        texts=[o['text'] for o in s['elements'] if o['kind']=='text'];assert all(row.split(': ',1)[0]+':' in texts and row.split(': ',1)[1] in texts for row in body.splitlines()),texts
    for heading,body in [('Баланс ресурсов','Ресурсы: 120'),('Баланс ресурсов','Ресурсы: 120\nРесурсы: 100'),('Баланс ресурсов','Ресурсы: 120\nИспользование: 100\nПримечание: текст'),('Произвольный заголовок','Ресурсы: 120\nИспользование: 100')]:
        assert page.evaluate('''([heading,body])=>{const r=finishNewDeck({theme:project.theme,slides:[{...blank(),heading,body}]},1,true);return r.report.includes('научных и экономических макетов 0,')}''',[heading,body]),(heading,body)
    variants=page.evaluate(r"""cases=>{
      const theme=project.theme;
      return cases.map(([heading,body])=>{
        const src={...blank(),heading,body,notes:'Проверка',source:'Условный пример'};
        const variants=[0,1].map(v=>window.structuredEditorialComposition(src,theme,0,v));
        const safe=variants.every(v=>v&&isSafeVisualTransformation(src,v,0)&&
          ['heading','body','notes','source','kicker'].every(k=>v[k]===src[k]));
        return {heading,safe,distinct:variants.every(Boolean)&&JSON.stringify(variants[0].elements)!==JSON.stringify(variants[1].elements),
          manual:slideCompositionOptions(src,0,theme,{catalog:true}).some(v=>v.label==='Научная композиция · широкие строки')};
      });
    }""",cases)
    assert all(v['safe'] and v['distinct'] and v['manual'] for v in variants),variants
    # Repeated role, varied geometry; neither slide is manually protected.
    rhythm=page.evaluate(r"""([heading,body])=>{
      const theme=project.theme,slides=[{...blank(),heading,body},{...blank(),heading:heading+' предприятия',body}];
      const out=finishNewDeck({theme,slides},2,true,{rhythm:'varied'});
      const geometry=s=>JSON.stringify(s.elements.filter(e=>e.kind==='text').map(e=>[e.x,e.y,e.w,e.h]));
      return {distinct:geometry(out.deck.slides[0])!==geometry(out.deck.slides[1]),preserved:out.deck.slides.every((s,i)=>s.body===slides[i].body),count:out.report.includes('научных и экономических макетов 2,')};
    }""",cases[0])
    assert all(rhythm.values()),rhythm
    # Real offline material extraction followed by the automatic design pipeline.
    extracted=page.evaluate('''cases=>{const material=cases.map(([heading,body])=>'## '+heading+'\\n'+body).join('\\n');const r=extractiveDeck('Доклад',material,7);return finishNewDeck({theme:project.theme,slides:r.deck},7,true)}''',cases)
    assert 'научных и экономических макетов 6,' in extracted['report'],extracted['report']
    assert len(extracted['deck']['slides'])==7
    raw=base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'));pr=Presentation(io.BytesIO(raw));assert len(pr.slides)==6
    for (_,body),s in zip(cases,pr.slides):
        texts=[getattr(sh,'text','') for sh in s.shapes];assert all(row.split(': ',1)[1] in texts for row in body.splitlines())
    page.click('#deckReviewOpen');page.locator('#deckReviewDialog').screenshot(path='/mnt/data/Presentation_AI_v53_structured.png');assert not errors,errors;b.close();print('PASS: 6 semantic-role layouts, strict rejection, preserved fields and PPTX')
