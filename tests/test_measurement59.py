from pathlib import Path
from playwright.sync_api import sync_playwright
import re
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
uncached=html.replace('measurementCache=new Map();try{return finishNewDeck','measurementCache=null;try{return finishNewDeck')
assert uncached!=html
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']); results=[]
    for source in [uncached,html]:
        page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(source)
        result=page.evaluate('''()=>{const t=validTheme({...themes[0],art:'editorial'});$('genIcons').checked=false;const slides=Array.from({length:60},(_,i)=>({...blank(),heading:'Аналитический тезис '+(i+1),body:i%10===0?'Тезис: Выпуск вырос\\nДоказательство: Данные за период':i%3===0?'Самостоятельный содержательный тезис.':'Первый аргумент.\\nВторой аргумент.',notes:'Заметки',source:'Учебный пример'}));slides[0].layout='title';slides[0].body='';slides[10].heading='Аргумент и доказательство';slides[20].theme=validTheme({...t,id:'custom',bg:'#ffffff',fg:'#000000'});slides[30].body='Длинный текст '.repeat(80);const original={theme:t,slides};let calls=0;const old=renderSlide;renderSlide=(...a)=>{calls++;return old(...a)};const before=performance.now();const result=finishNewDeck(original,60,true);const elapsed=performance.now()-before;const first=calls;const second=finishNewDeck(original,60,true);return {result,first,secondCalls:calls-first,elapsed,same:JSON.stringify(result)===JSON.stringify(second),left:document.querySelectorAll('.designMeasure').length}}''')
        assert result['same'] and result['left']==0 and not errors,errors
        results.append(result);page.close()
    b.close()
    old,new=results
    assert old['result']==new['result'],'Optimization altered the output or warnings'
    assert new['first']<old['first'],(old['first'],new['first'])
    assert new['first']==new['secondCalls'],'Unexpected cross-run cache'
    print(f"PASS: identical output, 60 slides; render calls {old['first']} -> {new['first']}; elapsed {old['elapsed']:.0f} -> {new['elapsed']:.0f} ms (single run, not a general benchmark)")
