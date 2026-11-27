import json,sys,unittest,threading,urllib.request,urllib.error
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import diagrams,server
M='Предприятие передаёт данные. Регулятор утверждает план.'
R={'from':'Предприятие','to':'данные','label':'передаёт','quote':'Предприятие передаёт данные.'}
class DiagramTests(unittest.TestCase):
 def test_valid(self):self.assertEqual(diagrams.validate({'relations':[R]},M),{'relations':[R]})
 def test_false_quote(self):
  with self.assertRaises(ValueError):diagrams.validate({'relations':[{**R,'quote':'Предприятие передаёт данные ежегодно.'}]},M)
 def test_unsupported_label(self):
  with self.assertRaises(ValueError):diagrams.validate({'relations':[{**R,'label':'уничтожает'}]},M)
 def test_duplicate_self_empty(self):
  for rows in ([R,R],[{**R,'to':R['from']}],[]):
   with self.subTest(rows=rows),self.assertRaises(ValueError):diagrams.validate({'relations':rows},M)
 def test_bounds(self):
  with self.assertRaises(ValueError):diagrams.validate({'relations':[{**R,'from':'a'*49}]},M)
 def test_http(self):
  h=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);t=threading.Thread(target=h.serve_forever,daemon=True);t.start()
  op=urllib.request.build_opener(urllib.request.ProxyHandler({}));url=f'http://127.0.0.1:{h.server_port}/api/diagram'
  def req(model='demo'):
   return op.open(urllib.request.Request(url,data=json.dumps({'model':model,'material':M}).encode(),headers={'Content-Type':'application/json'}))
  try:
   with patch.object(server,'models',return_value=['demo']),patch.object(server,'local_api',return_value={'response':json.dumps({'relations':[R]})}) as mock:
    with req() as r:self.assertEqual(json.load(r),{'relations':[R]})
    self.assertEqual(mock.call_args.args[0],'/api/generate')
    with self.assertRaises(urllib.error.HTTPError) as e:req('unknown')
    self.assertEqual(e.exception.code,422)
  finally:h.shutdown();h.server_close();t.join()
if __name__=='__main__':unittest.main()
