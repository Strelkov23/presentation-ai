import re,sys,threading,unittest,urllib.request,urllib.error
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
import server
class Static(unittest.TestCase):
 def test_all_scripts_served(self):
  http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
  op=urllib.request.build_opener(urllib.request.ProxyHandler({}));base=f'http://127.0.0.1:{http.server_port}'
  try:
   with op.open(base+'/') as r: html=r.read().decode()
   scripts=re.findall(r'<script src="([^"]+)"',html);self.assertIn('presenter.js',scripts);self.assertIn('photos.js',scripts)
   for name in scripts:
    with self.subTest(script=name),op.open(base+'/'+name) as r:
     self.assertEqual(r.status,200);self.assertEqual(r.read(),(root/name.split('?',1)[0]).read_bytes())
   with op.open(base+'/app.js?v=release_123') as r:
    self.assertEqual(r.read(),(root/'app.js').read_bytes())
    self.assertEqual(r.headers['Cache-Control'],'no-store')
   for bad in ['/app.js?v=', '/app.js?v=a&extra=1', '/missing.js?v=1', '/index.html?v=1', '/api/models?v=1', '/app.js?v='+('a'*65)]:
    with self.subTest(path=bad),self.assertRaises(urllib.error.HTTPError) as err:
     op.open(base+bad)
    self.assertEqual(err.exception.code,404)
  finally:http.shutdown();http.server_close();t.join()
if __name__=='__main__':unittest.main()
