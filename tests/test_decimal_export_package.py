from playwright.sync_api import sync_playwright
from browser_harness import editor_html
from pptx import Presentation
from zipfile import ZipFile
from io import BytesIO
import base64

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.set_content(editor_html())
    result=page.evaluate("""async () => {
      const cases=[['42',42],['−2,5',-2.5],['1 234,50',1234.5],['0',0],['0xFF',null],['1e3',null],['1 2',null],['9007199254740993',null]];
      const slides=[{...blank(),heading:'Диаграмма',layout:'chart',body:'A | 1 234,5\\nB | 0\\nC | −2,5'},{...blank(),heading:'Текст',layout:'free',elements:validElements([{kind:'text',text:'Проверка интервала',x:10,y:15,w:80,h:50,font:24,color:'#111111',lineSpacing:150,letterSpacing:2,italic:true}])}];
      project=validate({theme:themes[0],slides});selected=0;changed();
      const before=JSON.stringify(project),diag=[],data=await makePptx(diag).write({outputType:'base64'});
      return {data,parsed:cases.every(([v,n])=>chartNumber(v)===n),unchanged:JSON.stringify(project)===before};
    }""")
    assert result['parsed'] and result['unchanged']
    payload=base64.b64decode(result['data'])
    ppt=Presentation(BytesIO(payload))
    assert len(ppt.slides)==2
    with ZipFile(BytesIO(payload)) as z:
        chart=z.read('ppt/charts/chart1.xml').decode()
        assert '1234.5' in chart and '-2.5' in chart and '<c:v>0</c:v>' in chart
        xml=z.read('ppt/slides/slide2.xml').decode()
        assert 'val="150000"' in xml and 'sz="2400"' in xml
    browser.close()
    print('PASS: strict decimal data and native PowerPoint chart and typography')
