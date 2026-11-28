from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page()
    p.set_content(html)
    data='Учебные данные: производство стали — 120 тыс. тонн; потребление электроэнергии — 45 МВт·ч; инвестиции — 38 млн руб.'
    rows=p.evaluate('v=>materialSentenceParts(v,true)',data)
    assert len(rows)==3 and '120' in rows[0] and '45' in rows[1] and '38' in rows[2],rows
    assert ' '.join(rows)==data
    strategy='Три этапа: диагностика, пилот, масштабирование. Бюджет пилота 2 млн руб. Срок пилота 90 дней. Риски: нехватка данных и компетенций.'
    rows=p.evaluate('v=>materialSentenceParts(v,true)',strategy)
    assert len(rows)==4 and ' '.join(rows)==strategy,rows
    field='Метод: использован баланс. Расчёт проверен.'
    assert p.evaluate('v=>materialSentenceParts(v,true)',field)==[field]
    complex_claim='Выпуск — 120 единиц; при этом эффект не доказан.'
    assert p.evaluate('v=>materialSentenceParts(v,true)',complex_claim)==[complex_claim]
    r=p.evaluate('v=>extractiveDeck("Доклад",v,5,{distribute:true})',strategy)
    assert r['actual']==5 and r['shortfall']==0,r
    assert [s['body'] for s in r['deck'][1:]]==rows and r['used']==4,r
    inline='Стоимость 2 млн руб. Российской Федерации.'
    assert p.evaluate('v=>materialSentenceParts(v,true)',inline)==[inline]
    b.close()
    print('PASS: independent numeric entries and narrative paragraphs; protected structured fields')
