import os, tempfile, unittest, sys, json, threading, urllib.request
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import knowledge, semantic, server

class SemanticTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{'PRESENTATION_KNOWLEDGE_DB':str(Path(self.tmp.name)/'db.sqlite'),'PRESENTATION_EMBED_MODEL':'bge-m3:latest'});self.env.start();self.digest='v1';self.calls=0
    def tearDown(self):self.env.stop();self.tmp.cleanup()
    def api(self,path,payload=None):
        if path=='/api/tags':return {'models':[{'name':'bge-m3:latest','digest':self.digest}]}
        self.assertEqual(path,'/api/embed');self.assertFalse(payload['truncate']);self.calls+=1
        return {'embeddings':[[1.,0.] if any(k in t.lower() for k in ('завод','индустрия','производство')) else [0.,1.] for t in payload['input']]}
    def add(self,name,t):return knowledge.add(name,t.encode())
    def test_meaning_without_word_overlap(self):
        self.add('factory.txt','Завод выпускает продукцию.');self.add('space.txt','Орбита спутника.');self.assertEqual(knowledge.search('индустрия'),[])
        self.assertTrue(semantic.index(self.api)['complete']);r=semantic.search(self.api,'индустрия');self.assertEqual([x['name'] for x in r],['factory.txt']);self.assertEqual(r[0]['semantic_score'],1.);self.assertEqual(r[0]['matched_terms'],0)
        self.assertIn('[Источник: factory.txt]',knowledge.context('индустрия',results=r)['material'])
    def test_incremental_and_delete(self):
        a=self.add('a.txt','Завод.');semantic.index(self.api);n=self.calls;semantic.index(self.api);self.assertEqual(self.calls,n)
        self.add('b.txt','Производство.');self.assertFalse(semantic.status(self.api)['complete']);self.assertRaises(ValueError,semantic.search,self.api,'индустрия');semantic.index(self.api)
        knowledge.delete(a['id']);self.assertEqual(semantic.status(self.api)['indexed'],1);self.assertEqual(semantic.search(self.api,'индустрия')[0]['name'],'b.txt')
    def test_batch_resume(self):
        self.add('long.txt',('Завод '+('текст '*240)+'\n')*10)
        with patch.object(semantic,'BATCH',2):
            a=semantic.index(self.api);self.assertEqual(a['indexed'],2);self.assertFalse(a['complete'])
            while not a['complete']:a=semantic.index(self.api)
            self.assertEqual(a['total'],a['indexed'])
    def test_model_revision(self):
        self.add('a.txt','Завод.');semantic.index(self.api);self.digest='v2';self.assertEqual(semantic.status(self.api)['indexed'],0);self.assertRaises(ValueError,semantic.search,self.api,'индустрия');semantic.index(self.api);self.assertTrue(semantic.status(self.api)['complete'])
    def test_invalid_vectors(self):
        for bad in ([0,0],[float('nan'),1],[True,1],[]):
            with self.assertRaises(ValueError):semantic.vectors(lambda *a:{'embeddings':[bad]},'x',['test'])
    def test_missing_model(self):
        with self.assertRaises(ValueError):semantic.status(lambda *a:{'models':[]})
    def test_http(self):
        self.add('a.txt','Завод.');http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start();base=f'http://127.0.0.1:{http.server_port}';op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        def post(path,data):
            with op.open(urllib.request.Request(base+'/api/knowledge/'+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json'}),timeout=10) as r:return json.load(r)
        try:
            with patch.object(server,'local_api',self.api):
                self.assertFalse(post('semantic/status',{})['complete']);self.assertTrue(post('semantic/index',{})['complete']);self.assertEqual(post('search',{'query':'индустрия','semantic':True})['results'][0]['name'],'a.txt');self.assertIn('Завод',post('context',{'query':'индустрия','semantic':True})['material']);self.assertEqual(post('search',{'query':'индустрия'})['results'],[])
        finally:http.shutdown();http.server_close();thread.join()
if __name__=='__main__':unittest.main()
