"""Exercise production geometry checks against real Chromium DOM rectangles."""
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
source=(root/'design.js').read_text(encoding='utf-8')
code=source[source.index('function inspectRenderedGeometry('):source.index('function measureVisibleIssues(')]
html='''<style>
*{box-sizing:border-box}
.slide{position:relative;width:960px;height:540px;overflow:hidden;font:22px Arial}
.slide>*{position:absolute;margin:0}
.kicker{left:50px;top:25px;width:860px;height:25px}
.slide h1{left:50px;top:65px;width:860px;height:70px}
.content{left:50px;top:150px;width:860px;height:310px;overflow:hidden}
.foot{left:50px;top:510px;width:860px;height:20px;display:flex;justify-content:space-between;font-size:12px}
.chartrow{display:grid;grid-template-columns:100px 100px 40px}
.chartrow label,.chartrow span{overflow:hidden;white-space:nowrap}
.freeobj{position:absolute;overflow:hidden}
.imagegrid{position:absolute;top:150px;left:50px;width:860px;height:300px}
</style><article class="slide"><div class="kicker">Раздел</div><h1>Заголовок</h1>
<div class="content">Тезисы</div><div class="foot"><span>Источник</span><span>01</span></div></article>'''
cases=[
 ('',None),
 ('document.querySelector(".foot").style.top="535px"','Подпись источника'),
 ('document.querySelector(".foot span").textContent="X".repeat(400)','Подпись источника'),
 ('document.querySelector(".kicker").style.height="70px"','Надзаголовок'),
 ('document.querySelector("h1").style.height="120px"','наложение заголовка'),
 ('document.querySelector(".content").style.height="380px"','Текст или блок'),
 ("""document.querySelector(".content").innerHTML='<div class="chartrow"><label>Категория</label><div></div><span>123456789012345</span></div>'""",'Подпись диаграммы'),
 ("""document.querySelector(".slide").insertAdjacentHTML("beforeend", '<div class="imagegrid" style="height:380px"></div>')""",'Изображение или подпись'),
 ("""document.querySelector(".slide").insertAdjacentHTML("beforeend", '<div class="freeobj text" style="left:10px;top:160px;width:70px;height:20px">Очень длинный текст</div>')""",'Содержимое объекта'),
]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1000,'height':600})
    for mutation,expected in cases:
        page.set_content(html)
        page.evaluate('()=>{'+code+'\nwindow.inspectRenderedGeometry=inspectRenderedGeometry}')
        if mutation:page.evaluate('()=>{'+mutation+'}')
        result=page.evaluate('inspectRenderedGeometry(document.querySelector(".slide"))')
        assert (not result if expected is None else any(expected in x for x in result)),(expected,result)
    browser.close()
    print('PASS: 9 Chromium DOM geometry scenarios')
