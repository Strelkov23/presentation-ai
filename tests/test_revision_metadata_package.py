from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    result=page.evaluate("""() => {
      const s={...blank(),layout:'free',heading:'Тема',body:'Среда: лес\\nПитание: ягоды',source:'Источник',notes:'Доклад',elements:validElements(['Тема','Среда:','лес','Питание:','ягоды','Источник'].map(text=>({kind:'text',text})))};
      const before=JSON.stringify(s),a=revisedSlide(s,revisionTarget(s,null,2),'лес и луг'),b=revisedSlide(s,revisionTarget(s,null,1),'Место:');
      return {value:a.body==='Среда: лес и луг\\nПитание: ягоды',label:b.body==='Место: лес\\nПитание: ягоды',preserved:a.source===s.source&&a.notes===s.notes&&a.elements[2].x===s.elements[2].x,
        badLabel:revisedSlide(s,revisionTarget(s,null,1),'Место')===null,sourceProtected:revisionTarget(s,null,5)===null,
        ambiguous:revisionTarget({...s,elements:[...s.elements,{kind:'text',text:'лес'}]},null,2)===null,unchanged:JSON.stringify(s)===before};
    }""")
    assert all(result.values()),result
    browser.close()
    print('PASS: synchronized label and value edits preserve slide metadata')
