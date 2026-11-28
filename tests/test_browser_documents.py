"""Browser document parsing tests with no external service or network."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('dialog',lambda d:d.accept())
    page.set_content(editor_html())
    word=page.evaluate("""()=>window.PresentationBrowserDocuments.wordXml(
      '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Исследование</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>ВВП</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>42</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>')""")
    assert 'Исследование' in word['text'] and 'ВВП | 42' in word['text']
    sheet=page.evaluate("""()=>window.PresentationBrowserDocuments.sheetRows(
      {SheetNames:['Данные'],Sheets:{Данные:{'!ref':'A1:B1',A1:{v:2026},B1:{v:42}}}},
      {decode_range:()=>({s:{r:0,c:0},e:{r:0,c:1}}),encode_cell:({c})=>c?'B1':'A1'})""")
    assert '[Лист Данные]' in sheet['text'] and '2026 | 42' in sheet['text']
    page.click('#generate')
    page.locator('#docfiles').set_input_files({'name':'test.tsv','mimeType':'text/plain','buffer':'Год\tВыпуск\n2026\t42'.encode()})
    page.click('#docreplace')
    page.wait_for_function("document.getElementById('material').value.includes('2026 | 42')")
    assert '[Источник: test.tsv]' in page.input_value('#material')
    assert not errors,errors
    browser.close()
    print('PASS: Word XML, table values, TSV import and attribution; external parsers not exercised')
