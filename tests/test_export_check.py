import sys
import unittest
from pathlib import Path
from io import BytesIO
from base64 import b64encode
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'benchmarks'))
from pptx import Presentation
from pptx.util import Inches
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from PIL import Image
from export_check import check_pptx, chart_rows

class ExportCheckTest(unittest.TestCase):
    def setUp(self):
        def picture(color):
            buf=BytesIO()
            Image.new('RGB',(16,16),color).save(buf,format='PNG')
            return buf.getvalue()
        self.image=picture('white')
        self.other_image=picture('black')
        self.data='data:image/png;base64,'+b64encode(self.image).decode('ascii')
        self.other_data='data:image/png;base64,'+b64encode(self.other_image).decode('ascii')
        self.deck={'slides':[
            {'layout':'body','heading':'Тема','body':'Первый тезис\nВторой тезис','source':'Источник','notes':'Заметки докладчика'},
            {'layout':'chart','heading':'Динамика','body':'А | 1 234,5\nБ | 0\nВ | −2,5'},
            {'layout':'free','elements':[{'kind':'text','text':'Иллюстрация'},{'kind':'photo','image':self.data,'alt':'Белый квадрат'},{'kind':'text','text':'Скрытый текст','hidden':True}]}
        ]}
        p=Presentation()
        def add_text(slide,value):
            slide.shapes.add_textbox(Inches(1), Inches(1), Inches(5), Inches(1)).text=value
        s=p.slides.add_slide(p.slide_layouts[6])
        for text in ['Тема','Первый тезис','Второй тезис','Источник']:add_text(s,text)
        s.notes_slide.notes_text_frame.text='Заметки докладчика'
        s=p.slides.add_slide(p.slide_layouts[6]);add_text(s,'Динамика')
        data=CategoryChartData();data.categories=['А','Б','В'];data.add_series('Показатель',[1234.5,0,-2.5])
        s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED,Inches(1),Inches(1),Inches(5),Inches(3),data)
        s=p.slides.add_slide(p.slide_layouts[6]);add_text(s,'Иллюстрация')
        shape=s.shapes.add_picture(BytesIO(self.image),Inches(1),Inches(2))
        shape._element.nvPicPr.cNvPr.set('descr','Белый квадрат')
        buf=BytesIO();p.save(buf);self.payload=buf.getvalue()
    def test_complete(self):
        r=check_pptx(self.payload,self.deck)
        self.assertTrue(r['pass'],r)
        self.assertEqual(r['actual_count'],3)
        self.assertTrue(r['slides'][1]['chart_match'])
        self.assertTrue(r['slides'][0]['notes_present'])
        self.assertTrue(r['slides'][2]['picture_match'])
    def test_missing_fields(self):
        for key,value in [('heading','Другая тема'),('notes','Другие заметки'),('source','Другой источник'),('body','Отсутствующий тезис')]:
            with self.subTest(key=key):
                deck=deepcopy(self.deck);deck['slides'][0][key]=value
                self.assertFalse(check_pptx(self.payload,deck)['pass'])
    def test_chart_mismatch(self):
        for body in ['А | 1 234,5\nБ | 1\nВ | −2,5','А | 1 234,5\nВ | 0\nБ | −2,5']:
            with self.subTest(body=body):
                deck=deepcopy(self.deck);deck['slides'][1]['body']=body
                self.assertFalse(check_pptx(self.payload,deck)['pass'])
    def test_picture_count(self):
        deck=deepcopy(self.deck);deck['slides'][2]['elements'].append({'kind':'photo','image':self.other_data})
        self.assertFalse(check_pptx(self.payload,deck)['pass'])
    def test_same_count_wrong_image_or_description(self):
        for key,value in [('image',self.other_data),('alt','Неверное описание')]:
            with self.subTest(key=key):
                deck=deepcopy(self.deck)
                deck['slides'][2]['elements'][1][key]=value
                result=check_pptx(self.payload,deck)
                self.assertFalse(result['pass'],result)
                row=result['slides'][2]
                self.assertEqual(row['pictures'],row['expected_pictures'])
                self.assertFalse(row['picture_match'])

    def test_standard_picture_and_default_description(self):
        p=Presentation()
        slide=p.slides.add_slide(p.slide_layouts[6])
        shape=slide.shapes.add_picture(BytesIO(self.image),Inches(1),Inches(2))
        shape._element.nvPicPr.cNvPr.set('descr','Иллюстрация')
        buf=BytesIO();p.save(buf)
        result=check_pptx(buf.getvalue(),{'slides':[{'layout':'image','image':self.data}]})
        self.assertTrue(result['pass'],result)
        self.assertTrue(result['slides'][0]['picture_match'])
    
    def test_corrupt_and_wrong_count(self):
        self.assertFalse(check_pptx(b'broken',self.deck)['pass'])
        self.assertFalse(check_pptx(self.payload,{'slides':self.deck['slides'][:2]})['pass'])
    def test_native_chart_required(self):
        p=Presentation();s=p.slides.add_slide(p.slide_layouts[6]);s.shapes.add_textbox(Inches(1),Inches(1),Inches(4),Inches(2)).text='А | 1\nБ | 2'
        buf=BytesIO();p.save(buf)
        self.assertFalse(check_pptx(buf.getvalue(),{'slides':[{'layout':'chart','body':'А | 1\nБ | 2'}]})['pass'])
        self.assertTrue(check_pptx(buf.getvalue(),{'slides':[{'layout':'chart','body':'А | 1\nБ | 2','heading':'','notes':''} ]})['slides'][0]['chart_match'] is False)
    def test_duplicate_editable_objects(self):
        deck={'slides':[{'layout':'body','heading':'Повтор','body':'Повтор'}]}
        p=Presentation();slide=p.slides.add_slide(p.slide_layouts[6])
        slide.shapes.add_textbox(Inches(1),Inches(1),Inches(4),Inches(1)).text='Повтор'
        buf=BytesIO();p.save(buf)
        result=check_pptx(buf.getvalue(),deck)
        self.assertFalse(result['pass'])
        self.assertEqual(result['slides'][0]['missing_text'],['Повтор'])
        slide.shapes.add_textbox(Inches(1),Inches(2),Inches(4),Inches(1)).text='Повтор'
        buf=BytesIO();p.save(buf)
        self.assertTrue(check_pptx(buf.getvalue(),deck)['pass'])
    def test_no_substring_match(self):
        deck={'slides':[{'layout':'body','heading':'Тема','body':'10'}]}
        p=Presentation();slide=p.slides.add_slide(p.slide_layouts[6])
        for i,value in enumerate(['Тема','100']):
            slide.shapes.add_textbox(Inches(1),Inches(1+i),Inches(4),Inches(1)).text=value
        buf=BytesIO();p.save(buf)
        result=check_pptx(buf.getvalue(),deck)
        self.assertFalse(result['pass'])
        self.assertEqual(result['slides'][0]['missing_text'],['10'])
    def test_full_fallback_objects(self):
        for layout,body in [('body','\n'.join('Тезис '+str(i) for i in range(9))),
                            ('comparison','А\n---\nБ\n---\nВ'),
                            ('chart','A | 0xFF\nB | 2'),
                            ('process','А | Б | В')]:
            with self.subTest(layout=layout):
                p=Presentation();slide=p.slides.add_slide(p.slide_layouts[6])
                slide.shapes.add_textbox(Inches(1),Inches(1),Inches(8),Inches(4)).text=body
                buf=BytesIO();p.save(buf)
                deck={'slides':[{'layout':layout,'body':body}]}
                result=check_pptx(buf.getvalue(),deck)
                self.assertTrue(result['pass'],result)
    def test_native_structured_objects(self):
        for layout,body,objects in [('comparison','А\nПервый\nВторой\n---\nБ\nТретий',['А','Первый\nВторой','Б','Третий']),
                                    ('metrics','А | 15\nБ | 20',['А','15','Б','20'])]:
            with self.subTest(layout=layout):
                p=Presentation();slide=p.slides.add_slide(p.slide_layouts[6])
                for i,value in enumerate(objects):
                    slide.shapes.add_textbox(Inches(1),Inches(1+i),Inches(5),Inches(1)).text=value
                buf=BytesIO();p.save(buf)
                result=check_pptx(buf.getvalue(),{'slides':[{'layout':layout,'body':body}]})
                self.assertTrue(result['pass'],result)
    def test_strict_decimal(self):
        for body in ['А | 0xFF','А | 1e3','А | 1 2','А | 9007199254740993','А | 0.0000001','А | 1 | 2']:
            self.assertIsNone(chart_rows({'body':body}),body)
        self.assertIsNotNone(chart_rows(self.deck['slides'][1]))
if __name__=='__main__':unittest.main()
