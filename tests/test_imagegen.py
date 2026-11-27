import base64, io, os, sys, tempfile, unittest, threading, urllib.request, json
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import imagegen, server
class ImageGen(unittest.TestCase):
 def test_invalid(self):
  for data in ({},{'prompt':'x','steps':True},{'prompt':'x','seed':-1},{'prompt':'x','shape':'remote'},{'prompt':'x'*801},{'prompt':'x','seed':2**32}):
   with self.subTest(data=data),self.assertRaises(ValueError):imagegen.generate(data)
 def test_path(self):
  with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'PRESENTATION_IMAGE_MODEL':d}):
   self.assertIsNone(imagegen.model_dir());self.assertFalse(imagegen.status()['ready']);(Path(d)/'model_index.json').write_text('{}');self.assertEqual(imagegen.model_dir(),Path(d).resolve())
 def test_contract(self):
  calls=[]
  def fake(**kw):
   calls.append(kw);return SimpleNamespace(images=[Image.new('RGB',(kw['width'],kw['height']),'#3a8b99')])
  with patch.object(imagegen,'get_pipeline',return_value=(fake,'cpu')):r=imagegen.generate({'prompt':' test ','shape':'portrait','seed':42,'steps':15})
  self.assertEqual((r['width'],r['height'],r['seed']),(512,768,42));self.assertEqual(calls[0]['prompt'],'test');self.assertEqual(calls[0]['generator'].initial_seed(),42);self.assertEqual(Image.open(io.BytesIO(base64.b64decode(r['image'].split(',')[1]))).size,(512,768))
 def test_rejected(self):
  with patch.object(imagegen,'get_pipeline',return_value=(lambda **kw:SimpleNamespace(nsfw_content_detected=[True]),'cpu')):
   with self.assertRaises(ValueError):imagegen.generate({'prompt':'test'})
 def test_http(self):
  http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);t=threading.Thread(target=http.serve_forever,daemon=True);t.start();base=f'http://127.0.0.1:{http.server_port}';op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
  def req(path,data=None,origin=None):
   h={'Content-Type':'application/json'}
   if origin:h['Origin']=origin
   try:
    with op.open(urllib.request.Request(base+path,data=None if data is None else json.dumps(data).encode(),headers=h),timeout=10) as r:return r.status,json.load(r)
   except urllib.error.HTTPError as e:return e.code,json.load(e)
  try:
   self.assertEqual(req('/api/image/status')[0],200);self.assertEqual(req('/api/image/generate',{},'https://example.com')[0],403);self.assertEqual(req('/api/image/generate',{})[0],422)
   with patch.object(imagegen,'generate',side_effect=OSError('Модель не готова')):self.assertEqual(req('/api/image/generate',{'prompt':'x'}),(503,{'error':'Модель не готова'}))
   with patch.object(imagegen,'generate',return_value={'seed':42}):self.assertEqual(req('/api/image/generate',{'prompt':'x'}),(200,{'seed':42}))
  finally:http.shutdown();http.server_close();t.join()
