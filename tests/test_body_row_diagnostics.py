"""Conservative row-level content checks, targeted repair and preservation."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline
import server

def slide(heading,body='',layout='body'):
    return {'heading':heading,'body':body,'notes':'','source':'','layout':layout}

class RowDiagnostics(unittest.TestCase):
    def test_full_rows_only(self):
        a='Производственные предприятия ведут учёт материалов.'
        deck=[slide('Тема',layout='title'),slide('Учет',a+'\nДанная тема является актуальной.\n'+a.upper()),
              slide('Объяснение','Данная тема является актуальной, поскольку выпуск снизился на 5%.'),
              slide('Структура','Риск | Данная тема является актуальной.',layout='process')]
        self.assertEqual(pipeline.body_row_diagnostics(deck[1]),{'filler_rows':[2],'duplicate_rows':[3]})
        self.assertEqual(pipeline.content_defects(deck)['filler_rows'],[2])
        self.assertEqual(pipeline.content_defects(deck)['duplicate_rows'],[2])
        target=next(t for t in pipeline.outline_review_context([],deck,4)['targets'] if t['slide']==2)
        self.assertEqual(target['body_row_targets'],{'filler_rows':[2],'duplicate_rows':[3]})
        self.assertTrue(any('Шаблонная фраза' in w['message'] for w in pipeline.audit(deck,'',4)))
        self.assertTrue(any('Дословный повтор внутри' in w['message'] for w in pipeline.audit(deck,'',4)))
        self.assertEqual(pipeline.body_row_diagnostics(deck[2]),{'filler_rows':[],'duplicate_rows':[]})
        self.assertEqual(pipeline.body_row_diagnostics(deck[3]),{'filler_rows':[],'duplicate_rows':[]})
    def test_regression_and_numbers(self):
        clean=[slide('Тема',layout='title'),slide('Учёт','Выпуск составил 120 тонн.'),slide('Спрос','Спрос составил 90 тонн.')]
        bad=[clean[0],dict(clean[1],body=clean[1]['body']+'\nДанная тема имеет большое значение.'),clean[2]]
        moved=[clean[0],clean[1],dict(clean[2],body=clean[2]['body']+'\nДанная тема имеет большое значение.')]
        self.assertFalse(pipeline.revision_safe(clean,bad,'Выпуск 120 тонн. Спрос 90 тонн.',[],3))
        self.assertFalse(pipeline.revision_safe(bad,moved,'Выпуск 120 тонн. Спрос 90 тонн.',[],3))
        self.assertTrue(pipeline.revision_safe(bad,clean,'Выпуск 120 тонн. Спрос 90 тонн.',[],3))
        signed=slide('Динамика','Показатель выпуска изменился на +5%.\nПоказатель выпуска изменился на -5%.')
        self.assertEqual(pipeline.body_row_diagnostics(signed)['duplicate_rows'],[])
    def test_refine_targeted_repair(self):
        original=[slide('Тема',layout='title'),slide('Учёт','Выпуск 120 тонн.\nДанная тема является актуальной.'),
                  slide('Спрос','Спрос 90 тонн.'),slide('Запасы','Запасы 30 тонн.'),slide('Метод','Сопоставление объёмов.')]
        revised=[*original];revised[1]=dict(original[1],body='Выпуск 120 тонн.')
        calls=[];answers=iter([original,revised])
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload)
            return {'response':json.dumps({'slides':next(answers)},ensure_ascii=False),'done':True,'done_reason':'stop'}
        with patch.object(server,'local_api',side_effect=fake):
            r=server.generate({'topic':'Учёт','model':'local:7b','mode':'refine','count':5,
                'material':'Выпуск 120 тонн. Спрос 90 тонн. Запасы 30 тонн.'})
        self.assertEqual(len(calls),2)
        ctx=json.loads(calls[-1]['prompt'].split('\n',1)[1])
        target=next(v for v in ctx['review_targets'] if v['slide']==2)
        self.assertEqual(target['body_row_targets']['filler_rows'],[2])
        self.assertEqual(r['slides'][1]['body'],'Выпуск 120 тонн.')
        self.assertEqual(r['report']['content_defects']['filler_rows'],[])
if __name__=='__main__':unittest.main()
