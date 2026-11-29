"""Actual loopback HTTP boundary against a deterministic Presenton API fixture."""
import io
import json
import sys
import tempfile
import threading
import unittest
import uuid
import zipfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'benchmarks'))
import presenton_adapter as p

CASE={'id':'economics','topic':'Учебный пример','material':'Выпуск 120 тонн.',
      'task':'Не придумывай источники.','count':2,'required':['120'],'forbidden':['Росстат подтверждает']}
IDENT=str(uuid.UUID('12345678-1234-5678-1234-567812345678'))


def fixture():
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<Types/>')
        z.writestr('ppt/presentation.xml','<presentation/>')
        for i,body in enumerate(('Учебный пример','Выпуск 120 тонн.'),1):
            z.writestr(f'ppt/slides/slide{i}.xml',
                '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                '<p:sp><a:t>'+body+'</a:t></p:sp></p:sld>')
    return buf.getvalue()


class AdapterTest(unittest.TestCase):
    def test_api_and_artifact(self):
        requests=[];raw=fixture()
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def reply(self,status,data):
                self.send_response(status);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
            def do_POST(self):
                requests.append((self.path,json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
                self.reply(200,json.dumps({'presentation_id':IDENT,'edit_path':'/presentation?id='+IDENT,
                                           'path':'/app_data/exports/Учебный пример.pptx'}).encode())
            def do_GET(self):
                requests.append((self.path,None));self.reply(200,raw)
        http=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                output=Path(tmp)/'run'
                r=p.run_case(p.LocalPresenton(http.server_port,5),CASE,output,'editorial')
                self.assertEqual(requests[0][0],p.GENERATION_PATH)
                self.assertEqual(requests[0][1]['template'],'editorial')
                self.assertFalse(requests[0][1]['web_search'])
                self.assertFalse(requests[0][1]['trigger_webhook'])
                self.assertEqual(requests[0][1]['n_slides'],2)
                self.assertEqual(requests[1][0],p.export_path('/app_data/exports/Учебный пример.pptx'))
                self.assertEqual((output/'presentation.pptx').read_bytes(),raw)
                self.assertEqual(r['native_text_shapes'],2)
                self.assertTrue(r['count_matches'])
                self.assertEqual(r['missing_required'],[])
                with self.assertRaises(ValueError):p.run_case(p.LocalPresenton(http.server_port,5),CASE,output)
                self.assertEqual(len(requests),2)
        finally:http.shutdown();http.server_close();thread.join()
    def test_path_guards(self):
        for bad in ['https://outside.test/a.pptx','//localhost/a.pptx','/etc/passwd','/app_data/exports/../a.pptx',
                    '/app_data/exports/%2e%2e/a.pptx','/app_data/exports/a.pptx?x=1',
                    '/app_data/exports/a.pdf','/app_data/exports//a.pptx']:
            with self.subTest(path=bad),self.assertRaises(ValueError):p.export_path(bad)
    def test_lexical_report(self):
        r=p.inspect_pptx(fixture(),{**CASE,'count':3,'required':['не найдено'],'forbidden':['120']})
        self.assertFalse(r['count_matches']);self.assertEqual(r['missing_required'],['не найдено']);self.assertEqual(r['forbidden_found'],['120'])
        with self.assertRaises(zipfile.BadZipFile):p.inspect_pptx(b'not a zip',CASE)
    def test_invalid_requests(self):
        for count in (True,0,21):
            with self.assertRaises(ValueError):p.payload({**CASE,'count':count})
        with self.assertRaises(ValueError):p.payload(CASE,'arbitrary-template')
    def test_no_redirect(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def do_GET(self):
                self.send_response(302);self.send_header('Location','https://outside.test/');self.end_headers()
        http=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
        try:
            with self.assertRaisesRegex(ValueError,'302'):p.LocalPresenton(http.server_port,5).request('GET','/x')
        finally:http.shutdown();http.server_close();thread.join()
if __name__=='__main__':unittest.main()
