"""Browser-only document collection: source boundaries, search scope and insertion."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    checks=p.evaluate(r"""()=>{
      const db=window.PresentationBrowserKnowledge;
      const material='[Страница 7]\nВыпуск продукции составил 120 тонн.\n\n[Страница 8]\nПроизводственные затраты предприятия выросли.';
      const first=db.add('Отчёт.txt',material);
      const duplicate=db.add('Копия.txt',material);
      const second=db.add('Данные.txt','Выпуск продукции составил 150 тонн.');
      const results=db.search({query:'выпуск продукции',doc_ids:[first.id]});
      const plan=window.knowledgeInsertionPlan('Исходные заметки',results,new Set([0]));
      let unavailable=false;
      try{db.search({query:'выпуск',doc_ids:['missing']})}catch{unavailable=true}
      const checks={
        listed:db.list().length===2,
        duplicate:duplicate.duplicate&&duplicate.id===first.id,
        scoped:results.length===1&&results[0].doc_id===first.id,
        exact:results[0].body==='Выпуск продукции составил 120 тонн.',
        location:results[0].location==='[Страница 7]',
        metadata:db.search({query:'страница'}).length===0,
        forms:db.search({query:'производственного',expanded:true}).length===1,
        all:db.search({query:'выпуск продукции'}).length===2,
        invalidScope:unavailable,
        inserted:plan.added===1&&plan.material==='Исходные заметки\n\n[Источник: Отчёт.txt]\n[Страница 7]\nВыпуск продукции составил 120 тонн.',
        repeated:window.knowledgeInsertionPlan(plan.material,results,new Set([0])).duplicate===1,
        removed:db.remove(second.id)&&db.list().length===1
      };
      return checks;
    }""")
    assert all(checks.values()),checks
    browser.close()
    print('PASS: browser document search, literal source excerpts, scope and non-destructive insertion')
