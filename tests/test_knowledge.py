import os, tempfile, unittest, sys, json, base64, threading, urllib.request
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import knowledge, server, documents

class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{'PRESENTATION_KNOWLEDGE_DB':str(Path(self.tmp.name)/'db.sqlite')});self.env.start()
    def tearDown(self): self.env.stop();self.tmp.cleanup()
    def test_beyond_old_limit(self):
        text='Общий вводный материал.\n'*1500+'\nУникальный межотраслевой баланс и производство.'
        d=knowledge.add('report.txt',text.encode());self.assertGreater(d['characters'],20000);self.assertFalse(d['truncated']);self.assertIn('межотраслевой',knowledge.search('межотраслевой')[0]['body'])
    def test_dedup_delete_persistence(self):
        d=knowledge.add('one.txt','экономика планирование'.encode());self.assertTrue(knowledge.add('copy.txt','экономика планирование'.encode())['duplicate']);self.assertEqual(len(knowledge.list_docs()),1);self.assertEqual(knowledge.search('экономика')[0]['name'],'one.txt');self.assertTrue(knowledge.delete(d['id'])['deleted']);self.assertEqual(knowledge.search('экономика'),[])
    def test_locations(self):
        c=list(knowledge.chunks('[Страница 1]\nПервый текст\n[Страница 2]\nВторой текст'));self.assertEqual(c,[(1,'[Страница 1]','Первый текст'),(2,'[Страница 2]','Второй текст')]);self.assertTrue(all(len(x[2])<=knowledge.CHUNK for x in knowledge.chunks('а'*8000)))
    def test_safe_query(self):
        knowledge.add('report.txt','экономический обзор'.encode());self.assertTrue(knowledge.search('экономич* OR "'))
        with self.assertRaises(ValueError):knowledge.search('***')
    def test_limit(self):
        d=knowledge.add('long.txt',b'x'*(knowledge.MAX_TEXT+100));self.assertTrue(d['truncated']);self.assertEqual(d['characters'],knowledge.MAX_TEXT)
    def test_http(self):
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);t=threading.Thread(target=http.serve_forever,daemon=True);t.start();url=f'http://127.0.0.1:{http.server_port}';op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        def req(path,data=None):
            with op.open(urllib.request.Request(url+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'}),timeout=10) as r:return r.read()
        try:
            self.assertIn(b'kbSearch',req('/knowledge.js'));self.assertIn(b'chart',req('/datacharts.js'));d=json.loads(req('/api/knowledge/add',{'name':'source.txt','base64':base64.b64encode('Инвестиции 42'.encode()).decode()}));self.assertEqual(len(json.loads(req('/api/knowledge/list'))['documents']),1);self.assertEqual(json.loads(req('/api/knowledge/search',{'query':'инвестиции'}))['results'][0]['name'],'source.txt');self.assertIn('[Источник: source.txt]',json.loads(req('/api/knowledge/context',{'query':'инвестиции','material':'Мои данные'}))['material']);self.assertTrue(json.loads(req('/api/knowledge/delete',{'id':d['id']}))['deleted'])
        finally:http.shutdown();http.server_close();t.join()
if __name__=='__main__':unittest.main()
