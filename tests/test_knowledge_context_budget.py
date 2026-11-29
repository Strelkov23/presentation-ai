"""Context selection respects relevance, novelty, exact duplicate and size limits."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import knowledge

def row(i,body,doc=None):
    return {'doc_id':doc or str(i),'name':f'{i}.txt','position':i,
            'location':'','body':body,'matched_terms':1,'total_terms':3}

class ContextBudget(unittest.TestCase):
    def test_novelty_and_duplicates(self):
        rows=[row(1,'Выпуск и спрос.'),row(2,'Выпуск и спрос.'),
              row(3,'Выпуск и спрос. Отдельный комментарий.'),
              row(4,'Запасы и выпуск.'),row(5,'Спрос снизился.'),
              row(6,'Выпуск вырос.'),row(7,'Запасы выросли.')]
        original=knowledge.context('выпуск спрос запасы',results=rows)
        result=knowledge.context('выпуск спрос запасы',results=rows,slide_count=5)
        self.assertEqual(len(result['sources']),4)
        self.assertEqual(result['fragment_limit'],4)
        self.assertEqual(result['sources'][0]['position'],1)
        self.assertEqual(result['sources'][1]['position'],4)
        self.assertEqual(result['duplicate_fragments'],1)
        self.assertEqual(result['material'].count('Выпуск и спрос.\n'),1)
        self.assertEqual(len(original['sources']),7)
    def test_limits(self):
        rows=[row(i,f'Выпуск {i}.') for i in range(1,12)]
        for count,limit in [(5,4),(10,6),(15,8),(20,8)]:
            r=knowledge.context('выпуск',results=rows,slide_count=count)
            self.assertEqual(len(r['sources']),limit)
        r=knowledge.context('выпуск',material='x'*19999,results=rows,slide_count=5)
        self.assertEqual(r['sources'],[])
        self.assertEqual(len(r['material']),19999)
        for count in (True,4,100,'5'):
            with self.assertRaises(ValueError):knowledge.context('выпуск',results=rows,slide_count=count)
    def test_semantic_only_and_distinct_values(self):
        rows=[row(1,'Изменение составило +5%.'),row(2,'Изменение составило -5%.'),
              row(3,'Наблюдение за природой.')]
        r=knowledge.context('экономика',results=rows,slide_count=5)
        self.assertEqual([x['position'] for x in r['sources']],[1,2,3])
        self.assertIn('+5%',r['material'])
        self.assertIn('-5%',r['material'])
if __name__=='__main__':unittest.main()
