"""Cross-tab storage conflicts and corrupt saved drafts, using the full studio."""
import json
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

html=editor_html()
url='http://presentation.test/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    context=browser.new_context()
    context.route(url,lambda route:route.fulfill(status=200,content_type='text/html',body=html))
    context.route('http://presentation.test/favicon.ico',lambda route:route.fulfill(status=204,body=''))
    errors=[]
    a=context.new_page();a.on('pageerror',lambda e:errors.append(str(e)));a.goto(url)
    a.evaluate("()=>{slide().heading='Версия A';changed()}")
    b=context.new_page();b.on('pageerror',lambda e:errors.append(str(e)));b.goto(url)
    assert b.evaluate("slide().heading")=='Версия A'
    a.evaluate("()=>{slide().heading='Версия B';changed()}")
    b.wait_for_function("!document.getElementById('storageAlert').hidden")
    b.evaluate("()=>{slide().heading='Версия C';changed()}")
    assert b.evaluate("JSON.parse(localStorage.getItem('presentation-ai-v1')).slides[0].heading")=='Версия B'
    assert b.evaluate("slide().heading")=='Версия C'
    assert b.locator('#storageDownloadSaved').is_visible()
    b.once('dialog',lambda dialog:dialog.accept())
    b.click('#storageReplaceSaved')
    assert b.evaluate("JSON.parse(localStorage.getItem('presentation-ai-v1')).slides[0].heading")=='Версия C'
    assert b.locator('#storageAlert').is_hidden()
    a.wait_for_function("!document.getElementById('storageAlert').hidden")
    b.evaluate("localStorage.setItem('presentation-ai-v1','{damaged')")
    c=context.new_page();c.on('pageerror',lambda e:errors.append(str(e)));c.goto(url)
    assert c.locator('#storageAlert').is_visible()
    c.evaluate("()=>{slide().heading='Новая работа';changed()}")
    assert c.evaluate("localStorage.getItem('presentation-ai-v1')")=='{damaged'
    assert c.evaluate("slide().heading")=='Новая работа'
    c.once('dialog',lambda dialog:dialog.accept())
    c.click('#storageReplaceSaved')
    assert c.evaluate("JSON.parse(localStorage.getItem('presentation-ai-v1')).slides[0].heading")=='Новая работа'
    assert c.locator('#storageAlert').is_hidden()
    # Quota errors must leave the previous saved value and current in-memory work intact.
    c.evaluate("""()=>{window.originalStorageWrite=Storage.prototype.setItem;
      Storage.prototype.setItem=function(k,v){if(k==='presentation-ai-v1')throw new DOMException('Full','QuotaExceededError');return originalStorageWrite.call(this,k,v)};
      slide().heading='Несохранённая правка';changed();
    }""")
    assert c.locator('#storageRetry').is_visible()
    assert c.evaluate("JSON.parse(localStorage.getItem('presentation-ai-v1')).slides[0].heading")=='Новая работа'
    c.evaluate("()=>{Storage.prototype.setItem=window.originalStorageWrite}")
    c.click('#storageRetry')
    assert c.locator('#storageAlert').is_hidden()
    assert c.evaluate("JSON.parse(localStorage.getItem('presentation-ai-v1')).slides[0].heading")=='Несохранённая правка'
    # Accept a newer stored draft without forcing an overwrite. Undo remains available.
    a.wait_for_function("!document.getElementById('storageAlert').hidden")
    a.once('dialog',lambda dialog:dialog.accept())
    a.click('#storageOpenSaved')
    assert a.evaluate("slide().heading")=='Несохранённая правка'
    assert a.locator('#storageAlert').is_hidden()
    assert a.evaluate("JSON.parse(localStorage.getItem('presentation-ai-v1')).slides[0].heading")=='Несохранённая правка'
    assert a.locator('#undo').is_enabled()
    assert not errors,errors
    context.close();browser.close()
    print('PASS: cross-tab conflicts, damaged draft protection, quota recovery, and explicit overwrite')
