"""Cloud-first UX and persistent review report, with mocked HTTPS API."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
import json
ORIGIN='https://presentation-ai-pilot.example.workers.dev'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    html=editor_html().replace('Object.freeze({enabled:false})','Object.freeze({enabled:true})')
    assert 'Object.freeze({enabled:true})' in html
    calls=[]
    def route(r):
        path=r.request.url[len(ORIGIN):]
        if path=='/':
            r.fulfill(content_type='text/html',body=html)
        elif path=='/api/public/status':
            calls.append('status');r.fulfill(json={'ready':True})
        elif path=='/api/public/generate':
            calls.append('generate')
            data=r.request.post_data_json
            assert data['topic']=='Экономика'
            assert 'model' not in data
            assert data['task']==''  # server detects title-only mode
            slides=[{'layout':'title' if i==0 else 'body','heading':'Экономика' if i==0 else 'Тема '+str(i),'body':'' if i==0 else ('Межотраслевой баланс согласует ресурсы.' if i==1 else 'Самостоятельный тезис '+str(i)), 'notes':'','source':'','kicker':''} for i in range(5)]
            r.fulfill(json={'slides':slides,'report':{'term_coverage':{'visible':['межотраслевой баланс'],'notes_only':[],'absent':[]},'review_status':'improved','content_defects':{'filler_rows':[],'duplicate_rows':[3],'repeated_theses':[3,4],'similar_theses':[],'title_only':[],'markup':[]},'generic_headings':[4]}})
        else:r.abort()
    page.route(ORIGIN+'/**',route)
    page.goto(ORIGIN+'/')
    assert page.input_value('#genmode')=='hosted'
    assert page.locator('#genmode option[value=ai]').count()==0
    assert page.locator('#genmode option[value=browser]').count()==1
    page.evaluate("""()=>{
      document.getElementById('generate').click();
      document.getElementById('topic').value='Экономика';
      document.getElementById('count').value='5';
      document.getElementById('genTerms').value='межотраслевой баланс';
      document.getElementById('autoFinish').checked=false;
      document.getElementById('genProof').checked=false;
      if(document.getElementById('creationImages'))document.getElementById('creationImages').value='none';
    }""")
    assert page.locator('#loadmodels').is_hidden()
    # Online illustration search is a visible, explicit opt-in, not an extra model requirement.
    quick=page.locator('#quickCommonsImages')
    assert quick.is_visible() and not quick.is_checked()
    assert page.input_value('#creationImages')=='none'
    assert not page.locator('#createAdvanced').evaluate('(el)=>el.open')
    quick.check()
    assert page.input_value('#creationImages')=='commons'
    assert not page.locator('#createAdvanced').evaluate('(el)=>el.open')
    assert calls==[]
    quick.uncheck()
    assert page.input_value('#creationImages')=='none'
    assert calls==[]
    page.once('dialog',lambda d:d.dismiss())
    page.click('#makeai')
    assert calls==[]
    page.on('dialog',lambda d:d.accept())
    page.click('#makeai')
    page.wait_for_function("document.getElementById('lastAiReportOpen').disabled===false")
    assert calls==['status','generate']
    page.click('#lastAiReportOpen')
    assert 'Содержание уточнено' in page.locator('#lastAiReportBody').inner_text()
    assert 'межотраслевой баланс' in page.locator('#lastAiCurrentTerms').inner_text()
    defects=page.locator('#lastAiDefectPanel')
    assert defects.locator('button').count()==2
    assert 'Повтор строк' in defects.inner_text()
    assert 'Повтор тезисов' in defects.inner_text()
    assert 'Общий заголовок' in defects.inner_text()
    page.evaluate('window.beforeNavigation=JSON.stringify(project)')
    defects.locator('button[data-slide="3"]').click()
    assert page.evaluate('selected')==2
    assert page.evaluate('JSON.stringify(project)===beforeNavigation')
    assert not page.locator('#lastAiReportDialog').is_visible()
    page.evaluate("()=>{project.slides[2].body+=' Изменение.';changed()}")
    page.click('#lastAiReportOpen')
    assert defects.locator('button').count()==0
    assert 'Переходы отключены' in defects.inner_text()
    page.click('#lastAiReportClose')
    # A model format error must offer a short retry without silently making
    # a second paid request or changing the active project.
    page.evaluate("document.getElementById('generate').click()")
    page.evaluate("""()=>{
      document.getElementById('count').value='15';
      document.getElementById('topic').value='Сравнение моделей';
      document.getElementById('genTask').value='';
      document.getElementById('material').value='';
      window.beforeCloudFailure=JSON.stringify(project);
      window.failedGenerationCalls=[];
      window.originalHostedGenerate=PresentationHostedAI.generate;
      PresentationHostedAI.generate=async(r)=>{
        failedGenerationCalls.push(r);
        const e=Error('Модель не завершила ответ.');e.code='output';throw e;
      };
    }""")
    page.click('#makeai')
    page.wait_for_function("document.getElementById('cloudFallback').hidden===false")
    assert page.locator('#cloudShortDeck').is_visible()
    assert page.evaluate('failedGenerationCalls.length===1 && failedGenerationCalls[0].task===""')
    page.click('#cloudShortDeck')
    assert page.input_value('#count')=='5'
    assert page.input_value('#topic')=='Сравнение моделей'
    assert page.evaluate('failedGenerationCalls.length===1&&JSON.stringify(project)===beforeCloudFailure')
    assert page.locator('#cloudShortDeck').is_hidden()
    page.evaluate('()=>{PresentationHostedAI.generate=originalHostedGenerate;delete window.originalHostedGenerate;}')
    page.click('#cancelgen')
    page.evaluate("document.getElementById('generate').click()")
    page.click('#createAdvanced > summary')
    page.select_option('#genmode','browser')
    page.click('#createModelDetails > summary')
    assert page.locator('#loadmodels').is_visible()
    # Exercise actual hosted client against malformed and unavailable gateways.
    failures=[]
    def failure_route(r):
        endpoint=r.request.url.rsplit('/',1)[-1]
        failures.append(endpoint)
        status,body,content_type=responses.pop(0)
        if status==0:
            r.abort('failed')
        else:
            r.fulfill(status=status,body=body,content_type=content_type)
    responses=[
        (200,'null','application/json'),
        (403,'<html>forbidden</html>','text/html'),
        (503,'<html>gateway unavailable</html>','text/html'),
        (0,'','text/plain'),
        (200,'{"ready":true}','application/json'),
        (429,'<html>quota</html>','text/html'),
        (200,'{"ready":true}','application/json'),
        (503,'null','application/json'),
        (200,'{"ready":true}','application/json'),
        (200,'{"answer":"Готово"}','application/json'),
    ]
    page.route(ORIGIN+'/api/public/**',failure_route)
    for expected in ['некорректный ответ','Нет доступа','временно недоступен','Нет связи']:
        error=page.evaluate("""async()=>{try{await PresentationHostedAI.status();return ''}catch(e){return e.message}}""")
        assert expected in error,error
    error=page.evaluate("""async()=>{try{await PresentationHostedAI.generate({topic:'Тест',count:5});return ''}catch(e){return e.message}}""")
    assert 'ограничил запросы' in error,error
    # The fallback five-second cooldown must suppress a new inference call.
    before=len(failures)
    error=page.evaluate("""async()=>{try{await PresentationHostedAI.chat({question:'Тест',context:'',history:[]});return ''}catch(e){return e.message}}""")
    assert 'ограничил запросы' in error,error
    assert len(failures)==before
    page.wait_for_function("PresentationHostedAI.retrySeconds()===0",timeout=10000)
    # Force readiness expiry only for this simulated failure sequence.
    page.evaluate("()=>{const now=Date.now.bind(Date);Date.now=()=>now()+20000}")
    error=page.evaluate("""async()=>{try{await PresentationHostedAI.chat({question:'Тест',context:'',history:[]});return ''}catch(e){return e.message}}""")
    assert 'временно недоступен' in error,error
    answer=page.evaluate("""async()=>await PresentationHostedAI.chat({question:'Тест',context:'',history:[]})""")
    assert answer=={'answer':'Готово'}
    assert not responses
    assert failures==['status']*5+['generate','status','chat','status','chat'],failures
    # A slow readiness response must not keep the editor locked after cancel.
    cancelled=page.evaluate("""async()=>{
      const original=window.fetch,api=PresentationHostedAI,calls=[];
      const json=(value,status=200)=>new Response(JSON.stringify(value),{status,headers:{'Content-Type':'application/json'}});
      try{
        window.fetch=async()=>json({error:'Unavailable'},503);
        try{await api.status()}catch{}
        let release;
        const readiness=new Promise(resolve=>{release=resolve});
        window.fetch=async(path,options)=>{
          calls.push(path);
          if(path.endsWith('/status')){await readiness;return json({ready:true})}
          if(path.endsWith('/chat'))return json({answer:'Новый ответ'});
          throw Error('Unexpected request');
        };
        const first=api.generate({topic:'Отменяемый запрос',count:5}).then(()=>false,e=>/остановлен|отменён/.test(e.message));
        api.cancel();
        const unlocked=await Promise.race([first,new Promise(resolve=>setTimeout(()=>resolve(false),500))]);
        const second=api.chat({question:'Новый запрос',context:'',history:[]});
        release();
        const answer=await second;
        return {unlocked,answer:answer.answer,calls};
      }finally{window.fetch=original}
    }""")
    assert cancelled=={'unlocked':True,'answer':'Новый ответ','calls':['/api/public/status','/api/public/chat']},cancelled
    browser.close()
    print('PASS: cloud default, explicit consent, no model downloads, retained report and explicit fallback')
