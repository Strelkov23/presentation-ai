import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server,pipeline
class InitialEvidence(unittest.TestCase):
    def test_exact_context_budget(self):
        material='[Источник Статья]\n[Страница 7]\nВыборка 64 человека.\nДлительность 14 дней.'
        fragments=pipeline.chunks(material)
        rows=pipeline.initial_numeric_evidence(material,fragments)
        self.assertEqual({v for r in rows for v in r['values']},{'64','14'})
        self.assertTrue(all(r['text'] in material for r in rows))
        self.assertTrue(all(r['document']=='Статья' and r['location']=='стр. 7' for r in rows))
        self.assertLessEqual(sum(len(r['text']) for r in rows),2000)
    def test_first_request(self):
        requests=[]
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            requests.append(payload)
            return {'response':json.dumps({'slides':[{'heading':'Доклад'},{'heading':'Данные','body':'Выборка 64 человека'}]})}
        with patch.object(server,'local_api',side_effect=fake):
            server.generate(dict(topic='Доклад',model='local:7b',count=5,material='Выборка 64 человека.'))
        context=json.loads(requests[0]['prompt'].split('\n',1)[1])
        self.assertEqual(context['numeric_evidence'][0]['text'],'Выборка 64 человека.')
    def test_no_cross_slide_or_field_matches(self):
        slides=[dict(heading='Доклад',body='',notes=''),dict(heading='Конечный',body='спрос',notes='Конечный'),dict(heading='Предложение',body='Конечный',notes='спрос'),dict(heading='спрос',body='',notes='')]
        self.assertEqual(pipeline.term_coverage(slides,['Конечный спрос'])['absent'],['Конечный спрос'])
if __name__=='__main__':unittest.main()
