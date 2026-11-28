"""Real Chromium canvas checks and consistency of imported numeric series."""
from pathlib import Path
import subprocess
import json
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
app=(root/'app.js').read_text(encoding='utf-8')
table=(root/'datacharts.js').read_text(encoding='utf-8')
# Run production functions without loading the complete studio; the full studio
# is exercised by other browser regression tests.
chart=app[app.index('function chartNumber('):app.index('const chartData')]
fit=app[app.index('let exportMeasureContext=null;'):app.index('function exportTextSize(')]
checks=r"""
const assert=require('node:assert/strict');
const T=globalThis.TableCharts;
const standalone={};new Function('globalThis',TABLE_SOURCE)(standalone);
for(const value of ['0','-0','−2,5','1 234,50','1\u202f234.5','1\u00a0234','1 2','12%','0xFF','1e3','0.0000001','0.000001','9007199254740991','9007199254740992','123456789012345.67','1.0000000000000001','000.0100','1,5,6']){
 assert.equal(T.number(value),chartNumber(value),value);
 assert.equal(standalone.TableCharts.number(value),chartNumber(value),value);
}
const series=T.parse('Категория | Значение\nА | 1 234,5\nБ | −2,5');
assert.equal(series.length,1);
assert.equal(series[0].points[0].value,1234.5);
assert.equal(T.make(series[0],0).body,'А | 1 234,5\nБ | −2,5');
assert.equal(T.parse('Категория | Значение\nА | 1.0000000000000001\nБ | 2').length,0);
assert.equal(T.parse('Категория | Значение\nА | 1\n\nБ | 2').length,0);
assert.equal(T.parse('Категория | Значение\nА | 1\nБ | 2\n\nВ | 3\nГ | 4').length,1);
console.log('PASS: numeric import consistency, precision and table boundaries');
"""
subprocess.run(['node','-e',chart+'\n'+table+'\nconst TABLE_SOURCE='+json.dumps(table)+';\n'+checks],check=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page()
    page.set_content('<html><body></body></html>')
    page.add_script_tag(content=fit)
    result=page.evaluate(r"""() => {
      const normal=exportTextFit('Проверка',5,2,24,'Arial');
      const tiny=exportTextFit('W',.001,2,24,'Arial');
      const spaced=exportTextFit('A'+' '.repeat(400)+'B',2,.5,20,'Arial');
      const single=exportTextFit('A B',2,.5,20,'Arial');
      const multi=exportTextFit('A\n\nB',5,.3,20,'Arial');
      const long=exportTextFit('X'.repeat(500),5,2,24,'Arial');
      const cache=exportMeasureContext;
      exportTextFit('Пример',5,2,24,'Arial');
      const tracking=exportTextFit('W'.repeat(24),3,1,24,'Arial',false,{letterSpacing:6});
      const plain=exportTextFit('W'.repeat(24),3,1,24,'Arial');
      return {normal:normal.size===24&&normal.fits,tiny:!tiny.fits,
        spaced:!spaced.fits,single:single.fits,multi:!multi.fits,long:long.size<24,
        cache:cache===exportMeasureContext,invalid:!exportTextFit('x',0,2,20,'Arial').fits,
        crlf:exportTextFit('A\r\nB',5,2,24,'Arial').size===exportTextFit('A\nB',5,2,24,'Arial').size,
        tracking:tracking.size<=plain.size};
    }""")
    assert all(result.values()),result
    browser.close()
    print('PASS: 10 real canvas text fit checks')
