import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline
import server

class DraftRetryTests(unittest.TestCase):
    def setUp(self):
        self.plan={'outline':[{'heading':f'Понятие {i}','purpose':'Объяснение','fragments':[]} for i in range(5)]}
        self.draft={'slides':[{'heading':'Городская среда'},{'heading':'Транспорт','body':'Маршруты и доступность'},{'heading':'Жильё','body':'Организация районов'},{'heading':'Инфраструктура','body':'Социальные учреждения'},{'heading':'Выводы','body':'Связь элементов городской среды'}]}
    def run_model(self,outputs):
        calls=[]
        queue=iter(outputs)
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload)
            item=next(queue)
            if isinstance(item,Exception):raise item
            return {'response':json.dumps(item,ensure_ascii=False)}
        with patch.object(server,'local_api',side_effect=fake):
            result=server.generate({'topic':'Городская среда','model':'local:7b','mode':'pipeline','count':5})
        return result,calls
    def test_validation_retry_replaces_review(self):
        for bad in ({}, {'slides':[]}, {'slides':[{'heading':''}]}, OSError('temporary')):
            with self.subTest(bad=bad):
                result,calls=self.run_model([self.plan,bad,self.draft])
                self.assertEqual(len(calls),3)
                self.assertEqual(len(result['slides']),5)
                report=result['report']
                self.assertEqual(report['stages'],['План','Повтор черновика'])
                self.assertEqual(report['generation_metrics'][-1]['stage'],'Повтор черновика')
                self.assertIn('error',report['generation_metrics'][1])
                self.assertIn('Рецензия не выполнялась',report['stage_warning'])
                self.assertIn('Предыдущий ответ не прошёл валидацию',calls[-1]['prompt'])
    def test_no_retry_for_permanent_http_error(self):
        error=HTTPError('http://127.0.0.1:11434/api/generate',404,'missing',{},None)
        with self.assertRaises(HTTPError):self.run_model([self.plan,error])
    def test_both_attempts_fail(self):
        with self.assertRaises(ValueError):self.run_model([self.plan,{},{}])
    def test_regular_review(self):
        result,calls=self.run_model([self.plan,self.draft,self.draft])
        self.assertEqual(len(calls),3)
        self.assertEqual(result['report']['generation_metrics'][-1]['stage'],'Рецензия')
    def test_invalid_outline_is_not_replaced(self):
        with self.assertRaises(ValueError):self.run_model([{}])

if __name__=='__main__':unittest.main()
