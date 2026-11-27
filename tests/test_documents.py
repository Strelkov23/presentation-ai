import base64, io, json, sys, threading, unittest, urllib.request, urllib.error, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import documents,server,pipeline
from docx import Document
from openpyxl import Workbook
from reportlab.pdfgen import canvas
from pypdf import PdfWriter

def word():
    d=Document();d.add_paragraph('Текст исследования');t=d.add_table(rows=1,cols=2);t.cell(0,0).text='ВВП';t.cell(0,1).text='42';b=io.BytesIO();d.save(b);return b.getvalue()
def excel():
    w=Workbook();w.active.title='Статистика';w.active.append(['Год','Объём']);w.active.append([2026,42]);w.active.append(['Расчёт','=2+2']);b=io.BytesIO();w.save(b);return b.getvalue()
def pdf():
    b=io.BytesIO();c=canvas.Canvas(b);c.drawString(72,720,'Local analysis 42');c.showPage();c.drawString(72,720,'Second page');c.save();return b.getvalue()
class ImportTests(unittest.TestCase):
    def test_docx(self):
        d=documents.extract('test.docx',word());self.assertIn('Текст исследования',d['text']);self.assertIn('ВВП | 42',d['text'])
    def test_excel(self):
        d=documents.extract('test.xlsx',excel());self.assertIn('Статистика',d['text']);self.assertIn('2026 | 42',d['text']);self.assertNotIn('=2+2',d['text'])
    def test_pdf(self):
        d=documents.extract('test.pdf',pdf());self.assertIn('[Страница 2]',d['text']);self.assertIn('Local analysis 42',d['text'])
    def test_blank_pdf(self):
        w=PdfWriter();w.add_blank_page(width=100,height=100);b=io.BytesIO();w.write(b)
        with self.assertRaisesRegex(ValueError,'OCR'):documents.extract('empty.pdf',b.getvalue())
    def test_text_and_csv(self):
        self.assertIn('Тест',documents.extract('test.txt','Тест'.encode('cp1251'))['text']);self.assertIn('2026 | 42',documents.extract('test.csv','Год;Выпуск\n2026;42'.encode())['text'])
    def test_limit(self):
        d=documents.extract('test.md',b'a'*21000);self.assertEqual(d['characters'],20000);self.assertTrue(d['truncated'])
    def test_invalid(self):
        for name,data in [('bad.pdf',b'bad'),('bad.docx',b'bad'),('bad.xlsx',b'bad'),('bad.exe',b'123'),('../bad.txt',b'123'),('empty.txt',b''),('binary.txt',b'\x00')]:
            with self.subTest(name=name),self.assertRaises(ValueError):documents.extract(name,data)
    def test_zip_duplicate(self):
        b=io.BytesIO()
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore');
            with zipfile.ZipFile(b,'w') as z:z.writestr('word/document.xml','a');z.writestr('word/document.xml','b')
        with self.assertRaisesRegex(ValueError,'Повторяющиеся'):documents.extract('bad.docx',b.getvalue())
    def test_source_reference(self):
        material='[Источник: a.pdf]\n[Страница 2]\nПодтверждённый фрагмент исследования.\n[Источник: b.docx]\nДругой фрагмент материала.'
        fragments=pipeline.chunks(material)
        self.assertEqual(len(fragments),2)
        slide={'source':''}
        pipeline.evidence([{'fragment':'M01','quote':'Подтверждённый фрагмент исследования.'}],[slide],fragments)
        self.assertIn('a.pdf · стр. 2',slide['source']);self.assertNotIn('b.docx',slide['source'])
    def test_http(self):
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(http.server_port);opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        def call(data,origin=None):
            headers={'Content-Type':'application/json'}
            if origin:headers['Origin']=origin
            return opener.open(urllib.request.Request(base+'/api/extract',data=json.dumps(data).encode(),headers=headers),timeout=10)
        try:
            with call({'name':'test.docx','base64':base64.b64encode(word()).decode()}) as r:self.assertIn('ВВП',json.load(r)['text'])
            for d,origin,code in [({'name':'test.txt','base64':'???'},None,422),({'name':'test.txt','base64':'YQ=='},'https://elsewhere.test',403),([],None,422)]:
                with self.assertRaises(urllib.error.HTTPError) as e:call(d,origin)
                self.assertEqual(e.exception.code,code)
        finally:http.shutdown();http.server_close();thread.join()
if __name__=='__main__':unittest.main()
