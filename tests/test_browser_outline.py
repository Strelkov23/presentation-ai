"""Browser outline coherence, evidence separation, and larger model selection."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    result=p.evaluate("""async()=>{
      const ai=PresentationBrowserAI;
      const request={topic:'Госплан',count:5,material:'Проверяемый исходный текст.'};
      const titles=['Назначение','Организация','Методы','Ограничения'];
      const plan=ai.parseOutline(JSON.stringify({subtitle:'История и принципы',outline:titles.map(heading=>({heading,purpose:'Раскрыть '+heading}))}),5);
      const prompts=[];
      const d=await ai.buildDeck(request,async(prompt,n)=>{
        const data=JSON.parse(prompt.slice(prompt.lastIndexOf('\\\\n')+1));
        prompts.push(data);
        return JSON.stringify({slides:data.planned.map(s=>({heading:s.heading,body:'Пояснение: '+s.purpose,quote:'История и принципы'}))});
      },()=>{},()=>true,plan);
      let rejected=false;try{ai.parseOutline(JSON.stringify({outline:Array(4).fill({heading:'А',purpose:'Б'})}),5)}catch{rejected=true}
      return {d,prompts,rejected,id:ai.modelId('7b',true),request:ai.planRequest(request)};
    }""".replace("lastIndexOf('\\\\n')","lastIndexOf('\\n')"))
    assert result['d']['slides'][0]['body']=='История и принципы'
    assert [s['heading'] for s in result['d']['slides'][1:]]==['Назначение','Организация','Методы','Ограничения']
    assert all(not s['source'] for s in result['d']['slides'])
    assert len(result['prompts'])==2 and all(x['material']=='Проверяемый исходный текст.' for x in result['prompts'])
    assert result['rejected'] and result['id']=='Qwen2.5-7B-Instruct-q4f16_1-MLC'
    browser.close()
    print('PASS: outline and slide alignment, actual source quote guard, 7B model selection')
