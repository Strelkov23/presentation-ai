"""Ensure auto-design cannot hide a claim while keeping its metadata."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import re
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1440,'height':1000})
    errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(html)
    result=page.evaluate("""()=>{const t=validTheme({...themes[0],art:'editorial'});$('genIcons').checked=false;const s={...blank(),heading:'Экономический доклад',body:'Выпуск составил 120 единиц.\\nСпрос составил 90 единиц.',source:'Статья, с. 2',kicker:'Исследование',notes:'Заметки'};const input={theme:t,slides:[s]};const av=window.autoVisualCandidate,ed=window.editorialCandidate,ranked=window.rankedAutoVisualCandidate,bank=window.PresentationTemplateGeometry;
    try{
     window.editorialCandidate=()=>null;window.rankedAutoVisualCandidate=()=>null;
     const original=av(validate(input).slides[0],t);
     if(!original)throw Error('Missing fixture');
     const complete=finishNewDeck(input,1,true).deck.slides[0].layout;
     const bad=[],fallback=[];
     for(const change of [
      a=>a.filter(o=>o.text!=='Спрос составил 90 единиц.'),
      a=>a.map(o=>o.text==='Спрос составил 90 единиц.'?{...o,hidden:true}:o),
      a=>a.map(o=>o.text==='Спрос составил 90 единиц.'?{...o,opacity:0}:o),
      a=>a.map(o=>o.text==='Спрос составил 90 единиц.'?{...o,text:'Спрос составил 99 единиц.'}:o),
      a=>a.filter(o=>o.text!=='Статья, с. 2'),
      a=>a.filter(o=>o.text!=='Исследование')
     ]){
      window.autoVisualCandidate=(slide,theme)=>({...slide,layout:'free',theme,elements:change(original.elements)});
      const source=validate(input).slides[0];
      if(isSafeVisualTransformation(source,window.autoVisualCandidate(source,t)))throw Error('Unsafe visual accepted');
      const next=finishNewDeck(input,1,true).deck.slides[0];
      fallback.push(next.layout==='body'||isSafeVisualTransformation(source,next));
      window.PresentationTemplateGeometry=undefined;
      try{bad.push(finishNewDeck(input,1,true).deck.slides[0].layout)}
      finally{window.PresentationTemplateGeometry=bank}
     }
     return {complete,bad,fallback};
    }finally{window.autoVisualCandidate=av;window.editorialCandidate=ed;window.rankedAutoVisualCandidate=ranked;window.PresentationTemplateGeometry=bank}
    }""")
    assert result['complete']=='free',result
    assert result['bad']==['body']*6 and all(result['fallback']),result
    assert not errors,errors
    b.close()
    print('PASS: complete design accepted; missing, invisible or altered claims and attribution rejected')
