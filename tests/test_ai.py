import sys, unittest, threading, json, urllib.request, urllib.error
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

class AI(unittest.TestCase):
    def test_validate(self):
        x=server.validate_slides({'slides':[{'heading':'Тема','layout':'chart','source':'fake'},{'heading':'Вывод','layout':'chart'}]},5)
        self.assertEqual([s['layout'] for s in x],['title','body']);self.assertEqual(x[0]['source'],'')
        for bad in [{},{'slides':[]},{'slides':[{'heading':''}]},{'slides':[{'heading':'x','body':'x'*1501}]}]:
            with self.assertRaises(ValueError):server.validate_slides(bad,5)
    def test_http(self):
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'},{'name':'remote-cloud'}]}
            assert payload['model']=='local:7b' and payload['stream'] is False
            return {'response':json.dumps({'slides':[{'heading':'Тема'},{'heading':'Вывод','body':'Тезис','notes':'Доклад'}]})}
        with patch.object(server,'local_api',side_effect=fake):
            http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start();base='http://127.0.0.1:'+str(http.server_port);opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            def call(path,payload=None,headers=None):
                # Wait until the previous request's finally block releases the lock.
                # Reading an HTTP response is not a synchronization barrier for that thread.
                with server.LOCK:pass
                req=urllib.request.Request(base+path,data=None if payload is None else json.dumps(payload).encode(),headers=headers or {'Content-Type':'application/json'});return opener.open(req,timeout=5)
            try:
                self.assertEqual(json.load(call('/api/models'))['models'],['local:7b']);self.assertIn(b'Presentation AI',call('/').read());self.assertEqual(len(json.load(call('/api/generate',{'model':'local:7b','topic':'Тема','count':5}))['slides']),2)
                for path,payload,headers,status in [('/api/generate',{'model':'remote-cloud','topic':'Тема','count':5},None,422),('/api/generate',{'model':'local:7b','topic':'Тема','count':6},None,422),('/api/models',None,{'Origin':'https://example.com'},403),('/server.py',None,None,404)]:
                    with self.assertRaises(urllib.error.HTTPError) as e:call(path,payload,headers)
                    self.assertEqual(e.exception.code,status)
            finally:http.shutdown();http.server_close();thread.join()
if __name__=='__main__':unittest.main()
