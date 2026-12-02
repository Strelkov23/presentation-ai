from pathlib import Path
from io import BytesIO
import base64, json, subprocess, sys
from openpyxl import Workbook
from pptx import Presentation
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from documents import extract
wb=Workbook();ws=wb.active;ws.title='Промышленность';ws.append(['Год','Выпуск, млн руб.','Индекс, %']);
for i in range(10):ws.append([2015+i,12.5+i,100+i])
ws=wb.create_sheet('Другой лист');ws.append(['Год','Убыток']);ws.append([2024,-5]);ws.append([2025,-7]);buf=BytesIO();wb.save(buf)
material='[Источник: test.xlsx]\n'+extract('test.xlsx',buf.getvalue())['text']
js=(root/'datacharts.js').read_text();checks='''const assert=require('node:assert/strict');const T=globalThis.TableCharts; const series=T.parse(MATERIAL);assert.equal(series.length,3);assert.equal(series[0].points.length,10);assert.equal(series[0].points[0].value,12.5);assert.equal(series[0].sheet,'Промышленность');assert.equal(T.make(series[0],7).body.split('\\n').length,3);assert.match(T.make(series[0],7).source,/строки 9–11/);assert.equal(T.parse('Показатель | Значение\\nА | 1\\nА | 2').length,0);assert.equal(T.parse('Показатель | Значение\\nА | 1%\\nБ | 2%').length,0);assert.equal(T.parse('Показатель | Значение\\nА | 1\\nБ | -2').length,1);assert.equal(T.parse('Показатель\\tЗначение\\nА\\t1,5\\nБ\\t2').length,1);console.log('PASS: 10 table extraction and validation assertions');'''
subprocess.run(['node','-e',js+'\nconst MATERIAL='+json.dumps(material)+';\n'+checks],check=True)
from browser_harness import editor_html
axis_source=(root/'app.js').read_text(encoding='utf-8')
axis=axis_source[axis_source.index('function chartAxis('):axis_source.index('function renderBarChart(')]
axis_checks=r"""
const assert=require('node:assert/strict');
assert.deepEqual(chartAxis([12,25]),{min:0,max:25,step:5,ticks:[0,5,10,15,20,25]});
assert.deepEqual(chartAxis([-12,-25]),{min:-25,max:0,step:5,ticks:[-25,-20,-15,-10,-5,0]});
assert.deepEqual(chartAxis([-12,25]),{min:-20,max:30,step:10,ticks:[-20,-10,0,10,20,30]});
assert.deepEqual(chartAxis([0,0]),{min:0,max:1,step:.25,ticks:[0,.25,.5,.75,1]});
assert.deepEqual(chartAxis([.12,.25]).ticks,[0,.05,.1,.15,.2,.25]);
for(const values of [[-2.5,1234.5],[-.000001,.000002],[1,2],[-1,-2],[0,9007199254740991]]){
 const a=chartAxis(values);assert(a&&a.min<=Math.min(0,...values)&&a.max>=Math.max(0,...values));assert(a.ticks.includes(0));assert(a.ticks.length<=9);assert(a.ticks.every(Number.isFinite));
}
assert.equal(chartAxis([Infinity]),null);
assert.equal(chartAxis([]),null);
console.log('PASS: zero-inclusive D3 axis domains and finite decimal steps');
"""
subprocess.run(['node','-e',axis+'\n'+axis_checks],check=True)
html=editor_html()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e: errors.append(str(e)));page.set_content(html)
 page.click('[data-tool=elements]');page.click('#chartOpen');page.fill('#chartInput',material);page.click('#chartScan');assert page.locator('#chartSeries option').count()==3;page.select_option('#chartSeries','0');page.select_option('#chartStart','7');assert page.locator('#chartPreview .chartrow').count()==3;assert page.locator('#chartPreview .chart-axis-tick').count()>=3;page.click('#chartInsert');assert page.evaluate('project.slides.length')==5;assert page.evaluate('slide().layout')=='chart';assert '2022 | 19.5' in page.evaluate('slide().body');assert 'test.xlsx' in page.evaluate('slide().source');page.evaluate('async()=>{window.result=await makePptx().write({outputType:"base64"})}');ppt=Presentation(BytesIO(base64.b64decode(page.evaluate('window.result'))));assert len(ppt.slides)==5;txt=' '.join(s.text for s in ppt.slides[1].shapes if s.has_text_frame);assert 'test.xlsx' in txt;chart=next(sh.chart for sh in ppt.slides[1].shapes if sh.has_chart);assert list(chart.series[0].values)==[19.5,20.5,21.5];assert chart.value_axis.minimum_scale==0;assert chart.value_axis.maximum_scale==25;assert chart.value_axis.major_unit==5;page.click('#undo');assert page.evaluate('project.slides.length')==4;page.click('#redo');assert page.evaluate('project.slides.length')==5;assert not errors,errors;print('PASS: Excel to chart preview, range, native editable PPTX chart, undo and redo');b.close()
