import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pipeline,server
class MissingEvidence(unittest.TestCase):
    def test_exact_context(self):
        material='Выборка 64 человека.\nКонтрольная группа 32 человека.\nДлительность 14 дней.'
        slides=[dict(heading='Доклад',body='',notes='',source=''),dict(heading='Группа',body='Контрольная группа 32 человека.',notes='Длительность 14 дней.',source='')]
        rows=pipeline.missing_numeric_evidence(slides,material)
        self.assertEqual({v for r in rows for v in r['values']},{'64','14'})
        self.assertTrue(all(r['text'] in material for r in rows))
        self.assertTrue(all('32' not in r['values'] for r in rows))
    def test_refine_context(self):
        calls=[]
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload)
            return {'response':json.dumps({'slides':[{'heading':'Доклад'},{'heading':'Группа','body':'Группа 32 человека.'}]})}
        with patch.object(server,'local_api',side_effect=fake):
            r=server.generate(dict(topic='Доклад',material='Выборка 64 человека.\nГруппа 32 человека.',model='local:7b',count=5,mode='refine'))
        ctx=json.loads(calls[1]['prompt'].split('\n',1)[1])
        self.assertEqual(ctx['missing_numeric_evidence'][0]['values'],['64'])
        self.assertEqual(r['report']['missing_numeric_evidence'][0]['text'],'Выборка 64 человека.')
if __name__=='__main__':unittest.main()
