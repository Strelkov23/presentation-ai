"""Review context projection and continuation-specific context allocation."""
import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline
import server

class CompactReviewBudget(unittest.TestCase):
    def test_budget(self):
        full=pipeline.generation_options(20,prompt_chars=20000)
        suffix=pipeline.generation_options(2,prompt_chars=20000,continuation=True)
        self.assertEqual(full['num_ctx'],24576)
        self.assertEqual(suffix['num_ctx'],16384)
        self.assertEqual(suffix['num_predict'],2000)
        self.assertEqual(full['num_predict'],12000)
        self.assertEqual(pipeline.generation_options(15,continuation=True)['num_predict'],9000)
        self.assertEqual(pipeline.generation_options(2,prompt_chars=50000,continuation=True)['num_ctx'],32768)
    def test_projection(self):
        raw={'slides':[{'heading':'Доклад','arbitrary':'x'*20000},
            {'heading':'Выпуск','body':'Выпуск 120 тонн.','notes':'Полный текст заметок.',
             'fragment':'M01','quote':'Выпуск составил 120 тонн.','junk':{'payload':'y'*10000}},
            {'heading':'Спрос','body':'Спрос 90 тонн.','fragment':'M99','quote':'Недействительная цитата'}],
            'extraneous':'z'*10000}
        before=copy.deepcopy(raw)
        fragments=pipeline.chunks('Выпуск составил 120 тонн.')
        slides=pipeline.evidence(raw['slides'],server.validate_slides(raw,5),fragments)
        projected=pipeline.compact_review_draft(raw,slides,fragments)
        self.assertEqual(raw,before)
        self.assertEqual(set(projected),{'slides'})
        self.assertEqual(set(projected['slides'][1]),{'layout','heading','body','notes','fragment','quote'})
        self.assertEqual(projected['slides'][1]['quote'],raw['slides'][1]['quote'])
        self.assertEqual(projected['slides'][2]['quote'],'')
        self.assertEqual(projected['slides'][2]['fragment'],'')
        for s,row in zip(slides,projected['slides']):
            self.assertTrue(all(s[k]==row[k] for k in ('layout','heading','body','notes')))
        self.assertLess(len(json.dumps(projected)),len(json.dumps(raw))/10)
    def test_review_request(self):
        draft={'slides':[{'heading':'Доклад','junk':'X'*10000},
            {'heading':'Выпуск','body':'Выпуск 120 тонн.\nДанная тема является актуальной.'},
            {'heading':'Спрос','body':'Спрос 90 тонн.'},
            {'heading':'Запасы','body':'Запасы 30 тонн.'},
            {'heading':'Метод','body':'Сопоставление объёмов.'}]}
        revised=copy.deepcopy(draft)
        revised['slides'][1]['body']='Выпуск 120 тонн.'
        calls=[];answers=iter([draft,revised])
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload)
            return {'response':json.dumps(next(answers),ensure_ascii=False),'done':True,'done_reason':'stop'}
        with patch.object(server,'local_api',side_effect=fake):
            r=server.generate({'topic':'Учёт','model':'local:7b','mode':'refine','count':5,
                'material':'Выпуск 120 тонн. Спрос 90 тонн. Запасы 30 тонн.'})
        self.assertEqual(len(calls),2)
        ctx=json.loads(calls[-1]['prompt'].split('\n',1)[1])
        self.assertNotIn('junk',ctx['draft']['slides'][0])
        self.assertEqual(ctx['draft']['slides'][1]['body'],draft['slides'][1]['body'])
        self.assertEqual(r['slides'][1]['body'],'Выпуск 120 тонн.')
if __name__=='__main__':unittest.main()
