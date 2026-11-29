"""Document-level search scope before ranking and context construction."""
import os, tempfile, unittest, sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import knowledge, semantic

class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ,{'PRESENTATION_KNOWLEDGE_DB':str(Path(self.tmp.name)/'db.sqlite'),'PRESENTATION_EMBED_MODEL':'bge-m3:latest'})
        self.env.start()
    def tearDown(self):
        self.env.stop();self.tmp.cleanup()
    def add(self,name,body):return knowledge.add(name,body.encode())['id']
    def api(self,path,payload=None):
        if path=='/api/tags':return {'models':[{'name':'bge-m3:latest','digest':'mock'}]}
        return {'embeddings':[[1.,0.] for _ in payload['input']]}
    def test_scoped_before_limit(self):
        a=self.add('chosen.txt','Экономика целевой документ.')
        for i in range(16):self.add(f'other-{i}.txt',f'Экономика экономика экономика {i}.')
        results=knowledge.search('экономика',doc_ids=[a])
        self.assertEqual({r['doc_id'] for r in results},{a})
        self.assertIn('[Источник: chosen.txt]',knowledge.context('экономика',results=results)['material'])
        self.assertNotIn('other-',knowledge.context('экономика',results=results)['material'])
        self.assertEqual(knowledge.search('экономика',doc_ids=['f'*64]),[])
    def test_semantic_scope(self):
        a=self.add('chosen.txt','Завод производит продукцию.')
        self.assertTrue(semantic.index(self.api)['complete'])
        b=self.add('new.txt','Спутник на орбите.')
        self.assertFalse(semantic.status(self.api)['complete'])
        result=semantic.search(self.api,'индустрия',doc_ids=[a])
        self.assertEqual({r['doc_id'] for r in result},{a})
        with self.assertRaises(ValueError):semantic.search(self.api,'индустрия',doc_ids=[b])
        semantic.index(self.api)
        self.assertEqual({r['doc_id'] for r in semantic.search(self.api,'индустрия',doc_ids=[b])},{b})
    def test_invalid_scope(self):
        for value in ([], 'a'*64, ['bad'], [True], ['a'*64]*101):
            with self.subTest(value=value),self.assertRaises(ValueError):knowledge.search('экономика',doc_ids=value)
        self.assertEqual(knowledge.document_scope(['a'*64]*2),['a'*64])
if __name__=='__main__':unittest.main()
