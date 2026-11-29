"""Real local SQLite retrieval and strict quoted evidence with a mocked model."""
import json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server,knowledge
class ChatKnowledge(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ,{'PRESENTATION_KNOWLEDGE_DB':str(Path(self.tmp.name)/'db.sqlite')})
        self.env.start()
        self.a=knowledge.add('Отчёт А.txt','Выпуск составил 120 тонн. Спрос составил 90 тонн.'.encode())['id']
        self.b=knowledge.add('Отчёт Б.txt','Выпуск составил 999 тонн. Секретный материал.'.encode())['id']
        self.request={'model':'local:7b','question':'Каков выпуск?','context':'','history':[],'query':'выпуск','doc_ids':[self.a]}
    def tearDown(self):
        self.env.stop();self.tmp.cleanup()
    def run_answer(self,answer):
        calls=[]
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload)
            return {'response':json.dumps(answer,ensure_ascii=False),'done_reason':'stop'}
        with patch.object(server,'local_api',side_effect=fake):
            r=server.assistant_knowledge_chat(self.request)
        return r,calls
    def test_scoped_verified(self):
        r,calls=self.run_answer({'answer':'Выпуск 120 тонн [K1].','citations':[{'id':'K1','quote':'Выпуск составил 120 тонн.'}]})
        self.assertEqual(len(calls),1)
        ctx=json.loads(calls[0]['prompt'].split('\n',1)[1])
        self.assertEqual([x['name'] for x in ctx['excerpts']],['Отчёт А.txt'])
        self.assertNotIn('999',calls[0]['prompt'])
        self.assertEqual(r['sources'][0]['quote'],'Выпуск составил 120 тонн.')
        self.assertNotIn('body',r['sources'][0])
    def test_no_matches_no_inference(self):
        self.request['doc_ids']=['f'*64]
        with patch.object(server,'local_api',side_effect=AssertionError('unexpected inference')):
            r=server.assistant_knowledge_chat(self.request)
        self.assertEqual(r['sources'],[])
        self.assertIn('не найдено',r['answer'])
    def test_invalid_citations(self):
        for result in [
            {'answer':'Выпуск [K1].','citations':[{'id':'K1','quote':'Выпуск составил 999 тонн.'}]},
            {'answer':'Выпуск [K2].','citations':[{'id':'K1','quote':'Выпуск составил 120 тонн.'}]},
            {'answer':'Выпуск [K9].','citations':[]}
        ]:
            with self.subTest(result=result),self.assertRaises(ValueError):self.run_answer(result)
    def test_no_citations(self):
        r,_=self.run_answer({'answer':'Выдуманное число 999.','citations':[]})
        self.assertNotIn('999',r['answer']);self.assertEqual(r['sources'],[])
    def test_explicit_scope(self):
        for scope in (None,[],['bad']):
            self.request['doc_ids']=scope
            with self.assertRaises(ValueError):server.assistant_knowledge_chat(self.request)
if __name__=='__main__':unittest.main()
