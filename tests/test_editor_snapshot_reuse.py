"""Avoid duplicate snapshots and unnecessary rendering during metadata edits."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.set_content(editor_html())
    result=p.evaluate(r"""()=>{
      project=validate({theme:themes[0],slides:Array.from({length:100},(_,i)=>({...blank(),heading:'Слайд '+(i+1)}))});
      selected=0;changed();selected=20;refresh();
      const original=JSON.stringify,previous=JSON.stringify(project);
      let scans=0;const stacks=[];
      JSON.stringify=function(v,...args){if(v===project){scans++;stacks.push(new Error().stack)}return original(v,...args)};
      try{
        move(1);
        const mutationScans=scans;
        const moved=selected===21&&slide().heading==='Слайд 21';
        scans=0;$('undo').click();
        const undoScans=scans,undone=selected===20&&original(project)===previous;
        scans=0;$('redo').click();
        const redoScans=scans,redone=selected===21&&slide().heading==='Слайд 21';
        const stage=$('stage').firstElementChild,thumbs=[...$('thumbs').querySelectorAll('.mini .slide')];
        $('imageAlt').value='Уникальное описание';$('imageAlt').dispatchEvent(new Event('input',{bubbles:true}));
        const untouched=stage===$('stage').firstElementChild&&[...$('thumbs').querySelectorAll('.mini .slide')].every((n,i)=>n===thumbs[i]);
        const pending=typingSaves.pending;
        $('imageAlt').dispatchEvent(new Event('blur'));
        const flushed=!typingSaves.pending;
        return {mutationScans,undoScans,redoScans,moved,undone,redone,untouched,pending,flushed,stacks};
      }finally{JSON.stringify=original}
    }""")
    # Other UI modules can inspect the whole project; the core path itself
    # must perform at most one snapshot on a mutation, zero on restore.
    assert result['mutationScans']==1,result
    assert result['undoScans']==0 and result['redoScans']==0,result
    assert all(result[k] for k in ('moved','undone','redone','untouched','pending','flushed')),result
    assert not errors,errors
    browser.close()
    print('PASS: navigation-aware snapshot reuse and buffered image descriptions')
