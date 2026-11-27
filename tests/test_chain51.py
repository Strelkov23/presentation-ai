from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
import io,base64,re
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
 page.evaluate('''()=>{project=validate({theme:themes[1],slides:[{...blank(),heading:'Последовательность планирования',body:'Баланс → определяет → План\\nПредприятие → передаёт → Данные\\nДанные → формируют → Баланс\\nПлан → задаёт → Задание',notes:'Учебный пример, не описание реального процесса',source:'Условный пример'}]});selected=0;changed()}''')
 result=page.evaluate('''()=>{const s=slide(),r=explicitDiagramCandidate(s,themeOf(s));return {elements:r?.elements,body:r?.body,source:r?.source,notes:r?.notes}}''')
 print([(o['text'],o['font'],o['group']) for o in result['elements'] if o['kind']=='text'])
 nodes=[o['text'] for o in result['elements'] if o['kind']=='text' and o['group'].startswith('chain-node-')];assert nodes==['Предприятие','Данные','Баланс','План','Задание'],nodes
 assert result['body']==page.evaluate('slide().body') and result['notes']==page.evaluate('slide().notes') and result['source']=='Условный пример'
 for body in ['A → x → B\nA → y → C','A → x → B\nB → y → A','A → x → B\nC → y → D','A → x → B\nb → y → C','A → x → C\nB → y → C']:
  assert page.evaluate('''body=>{const s=slide(),r=explicitDiagramCandidate({...s,body},themeOf(s));return r&&r.elements.every(o=>!o.group.startsWith('chain-node-'))}''',body),body
 for body in ['A → x → B\nB → y → C','A → x → B\nB → y → C\nC → z → D']:
  assert page.evaluate('''body=>{const s=slide(),r=explicitDiagramCandidate({...s,body},themeOf(s));return r&&r.elements.filter(o=>o.kind==='text'&&o.group.startsWith('chain-node-')).length===body.split('\\n').length+1}''',body),body
 page.evaluate('''()=>{project=finishNewDeck(project,1,true).deck;changed()}''');raw=page.evaluate("async()=>await makePptx().write({outputType:'base64'})");deck=Presentation(io.BytesIO(base64.b64decode(raw)));texts=[getattr(sh,'text','') for sh in deck.slides[0].shapes];assert texts.count('Данные')==1 and texts.count('↓')==4 and all(x in texts for x in ['передаёт','формируют','определяет','задаёт','Условный пример']);page.locator('#stage').screenshot(path='/mnt/data/Presentation_AI_v51_chain.png');assert not errors,errors;b.close();print('PASS: ordered chain, no false merges, native text and source preserved')
