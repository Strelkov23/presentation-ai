"""Closed-cycle geometry and editable browser/PPTX regressions."""
from pathlib import Path
import base64, io, subprocess
from playwright.sync_api import sync_playwright
from pptx import Presentation
from browser_harness import editor_html
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'diagrams.js').read_text(encoding='utf-8')
code=src[src.index('function chainOrder('):src.index('function fits(')]
setup=r"""
const assert=require('node:assert/strict');
const window={},contrast=()=>10,mix=()=> '#e6e6e6',themeContrast=()=>10;
const exportTextSize=(v,w,h,p)=>p,blank=()=>({}),validElements=a=>a,fits=()=>true;
"""
tests=r"""
const make=pairs=>pairs.map(([from,to,label])=>({from,to,label,quote:from+' → '+label+' → '+to}));
const theme={bg:'#ffffff',fg:'#222222',ac:'#336699',font:'Arial'};
for(const n of [2,3,4]){
 const rows=make(Array.from({length:n},(_,i)=>['Node '+i,'Node '+((i+1)%n),'Edge '+i])).reverse();
 const order=cycleOrder(rows);
 assert.equal(order.length,n);
 assert(order.every((r,i)=>r.to===order[(i+1)%n].from));
 const s={layout:'body',heading:'Cycle',body:rows.map(r=>r.quote).join('\n'),source:'Source',notes:'Notes',kicker:'Section'};
 const next=build(rows,s,theme,true);
 assert(['heading','body','source','notes','kicker'].every(k=>next[k]===s[k]));
 assert.equal(next.elements.filter(e=>e.kind==='text'&&e.group.startsWith('cycle-node-')).length,n);
 assert.equal(next.elements.filter(e=>e.text==='↓').length,n-1);
 assert.equal(next.elements.filter(e=>e.text==='←').length,1);
 assert(rows.every(r=>[r.from,r.label].every(v=>next.elements.some(e=>e.text===v))));
 assert(next.elements.length<=40&&next.elements.every(e=>e.x>=0&&e.y>=0&&e.w>=.2&&e.h>=.2&&e.x+e.w<=100.001&&e.y+e.h<=100.001));
}
for(const p of [
 [['A','B','x'],['B','C','y']],
 [['A','B','x'],['A','C','y']],
 [['A','B','x'],['B','A','y'],['C','D','z'],['D','C','w']],
 [['A','A','x'],['B','B','y']],
 [['A','B','x'],['B','a','y']]
])assert.equal(cycleOrder(make(p)),null);
console.log('PASS: closed cycle ordering, direction, labels, geometry and rejection');
"""
subprocess.run(['node','-e',setup+code+tests],cwd=ROOT,check=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(editor_html())
    result=page.evaluate(r"""()=>{
      const theme=themes.find(t=>t.id==='science');
      const s={...blank(),layout:'body',heading:'Цикл управления',body:'План → задаёт → Действие\nДействие → проверяется → Контроль\nКонтроль → уточняет → План',source:'Учебный пример',notes:'Доклад'};
      project=validate({theme,slides:[s]});selected=0;changed();
      const original=slide(),before=JSON.stringify(project),next=explicitDiagramCandidate(original,theme);
      return {next,unchanged:before===JSON.stringify(project),safe:!!next&&isSafeVisualTransformation(original,next),nodes:next?.elements.filter(e=>e.kind==='text'&&e.group.startsWith('cycle-node-')).map(e=>e.text)};
    }""")
    assert result['safe'] and result['unchanged'],result
    assert result['nodes']==['План','Действие','Контроль'],result
    page.evaluate('(s)=>{project=validate({...project,slides:[s]});selected=0;changed()}',result['next'])
    raw=base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'))
    ppt=Presentation(io.BytesIO(raw))
    texts=[getattr(sh,'text','') for sh in ppt.slides[0].shapes]
    assert all(v in texts for v in ['План','Действие','Контроль','задаёт','проверяется','уточняет','Учебный пример','←']),texts
    assert texts.count('План')==1 and not errors,errors
    browser.close()
    print('PASS: browser feedback diagram and native editable PPTX')
