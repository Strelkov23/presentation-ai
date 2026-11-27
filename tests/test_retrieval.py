import os, tempfile, unittest, sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import knowledge

class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{'PRESENTATION_KNOWLEDGE_DB':str(Path(self.tmp.name)/'db.sqlite')});self.env.start()
    def tearDown(self):self.env.stop();self.tmp.cleanup()
    def add(self,name,text):return knowledge.add(name,text.encode())
    def test_inflected(self):
        self.add('analysis.txt','Показатели промышленного производства.')
        self.assertEqual(knowledge.search('промышленные производства',False)[0]['matched_terms'],1)
        self.assertEqual(knowledge.search('промышленные производства')[0]['matched_terms'],2)
    def test_coverage(self):
        self.add('single.txt','Баланс баланс баланс баланс баланс')
        self.add('two.txt','Баланс и инвестиции')
        self.assertEqual(knowledge.search('баланс и инвестиции')[0]['name'],'two.txt')
    def test_context_and_diversity(self):
        self.add('a.txt',('Баланс и развитие. '+('текст '*240)+'\n')*10)
        self.add('b.txt','Баланс инвестиции')
        r=knowledge.context('баланс','Мой материал')
        self.assertTrue(r['material'].startswith('Мой материал\n\n'))
        self.assertEqual({x['name'] for x in r['sources']},{'a.txt','b.txt'})
        self.assertLessEqual(len(r['material']),20000)
        self.assertLessEqual(sum(x['name']=='a.txt' for x in r['sources']),3)
    def test_duplicate_and_budget(self):
        self.add('one.txt','Межотраслевой баланс.')
        r=knowledge.context('баланс');again=knowledge.context('баланс',r['material']);self.assertEqual(again['material'],r['material']);self.assertEqual(again['sources'],[])
        full='а'*19995;self.assertEqual(knowledge.context('баланс',full)['material'],full)
    def test_no_hits(self):
        self.add('one.txt','Баланс');r=knowledge.context('орбита','мой текст');self.assertEqual(r['material'],'мой текст');self.assertEqual(r['found'],0)
    def test_invalid(self):
        for query in ('и для на','***'):
            with self.assertRaises(ValueError):knowledge.search(query)
        with self.assertRaises(ValueError):knowledge.context('баланс','а'*20001)
        with self.assertRaises(ValueError):knowledge.search('баланс','yes')
if __name__=='__main__':unittest.main()
