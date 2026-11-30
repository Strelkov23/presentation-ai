"""Project archive must preserve other-tab writes and corrupted storage."""
from pathlib import Path
import subprocess
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'library.js').read_text(encoding='utf-8')
code=src[src.index('function createLibraryStore('):src.index('const libraryStore=')]
tests=r"""
const assert=require('node:assert/strict');
const item=id=>({id,name:'Проект '+id,project:{slides:[]}});
let raw=null,writes=0,broken=false;
const read=()=>raw,write=v=>{if(broken)throw Error('quota');raw=v;writes++};
const first=createLibraryStore(read,write),second=createLibraryStore(read,write);
assert(first.save([item('a')]));assert.equal(writes,1);
assert(!second.save([item('b')]));assert.equal(second.status,'conflict');
assert.equal(JSON.parse(raw)[0].id,'a');assert.equal(writes,1);
assert(second.reload());assert(second.save([...second.items,item('b')]));
assert(!first.save([]));assert.equal(JSON.parse(raw).length,2);
assert(first.reload());assert(first.save(first.items.filter(x=>x.id!=='a')));
assert.equal(JSON.parse(raw)[0].id,'b');
for(const v of ['{broken','{}',JSON.stringify([item('a'),item('a')]),JSON.stringify([{id:'a',name:'A',project:'bad'}]),JSON.stringify(Array.from({length:51},(_,i)=>item(String(i))))]){
 raw=v;assert(!first.reload());assert.equal(first.status,'invalid');assert(!first.save([]));assert.equal(raw,v);
}
raw=null;assert(first.reload());broken=true;assert(!first.save([item('c')]));assert.equal(first.status,'unavailable');
assert.equal(raw,null);broken=false;assert(first.save([item('c')]));assert.equal(JSON.parse(raw)[0].id,'c');
console.log('PASS: protected project library storage');
"""
subprocess.run(['node','-e',code+tests],cwd=ROOT,check=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    context=browser.new_context()
    html=editor_html()
    origin='https://presentation-library.example'
    def route(r):
        if r.request.url==origin+'/':
            r.fulfill(content_type='text/html',body=html)
        else:
            r.abort()
    context.route('**/*',route)
    a,b=context.new_page(),context.new_page()
    for page in (a,b):
        page.goto(origin+'/')
        page.on('dialog',lambda d:d.accept())
        page.evaluate("document.getElementById('library').click()")
    a.fill('#projectName','Первая копия')
    a.click('#archive')
    assert 'Копия сохранена' in a.locator('#libraryMessage').inner_text()
    b.fill('#projectName','Вторая копия')
    b.click('#archive')
    assert 'другой вкладке' in b.locator('#libraryMessage').inner_text()
    b.click('#closeLibrary')
    b.evaluate("document.getElementById('library').click()")
    assert 'Первая копия' in b.locator('#libraryList').inner_text()
    b.fill('#projectName','Вторая копия')
    b.click('#archive')
    assert b.locator('#libraryList .libraryentry').count()==2
    a.click('#closeLibrary')
    a.evaluate("document.getElementById('library').click()")
    assert a.locator('#libraryList .libraryentry').count()==2
    # Open a saved copy without discarding the other archive entry.
    a.locator('#libraryList .libraryentry').first.get_by_role('button',name='Открыть',exact=True).click()
    assert a.locator('#libraryDialog').is_hidden()
    assert a.evaluate("JSON.parse(localStorage.getItem('presentation-ai-library-v3')).length")==2
    a.evaluate("localStorage.setItem('presentation-ai-library-v3','{broken')")
    a.evaluate("document.getElementById('library').click()")
    assert 'защищена от перезаписи' in a.locator('#libraryMessage').inner_text()
    a.fill('#projectName','Новая копия')
    a.click('#archive')
    assert a.evaluate("localStorage.getItem('presentation-ai-library-v3')")== '{broken'
    context.close()
    browser.close()
    print('PASS: two-tab archive workflow and damaged storage preservation')
