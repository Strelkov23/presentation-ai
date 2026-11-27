import sys, unittest, json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server, pipeline

class Pipeline(unittest.TestCase):
    def setUp(self):
        self.material='Объём выпуска составил 120 единиц. Методика описана в отчёте.'
        self.request={'topic':'Производство','model':'local:7b','count':5,'material':self.material,'mode':'pipeline'}
        self.plan={'outline':[{'heading':f'Тема {i}','purpose':'Цель'} for i in range(5)]}
        self.draft={'slides':[{'heading':'Производство'},{'heading':'Итоги','body':'Выпуск 999 единиц','fragment':'M01','quote':'ложная цитата из отчёта'},{'heading':'Итоги','body':'x'*400},{'heading':'Методика','body':'Описание'},{'heading':'Вывод','body':'Выводы'}]}
        self.review={'slides':[{'heading':'Производство'},{'heading':'Итоги','body':'Выпуск 120 единиц','fragment':'M01','quote':'Объём выпуска составил 120 единиц.'},{'heading':'Обзор','body':'Обзор материала'},{'heading':'Методика','body':'Описание'},{'heading':'Вывод','body':'Выводы'}]}
    def run_with(self,plan,draft,review):
        payloads=iter([plan,draft,review]); calls=[]
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload); obj=next(payloads)
            if isinstance(obj,Exception):raise obj
            return {'response':json.dumps(obj,ensure_ascii=False)}
        with patch.object(server,'local_api',side_effect=fake):out=server.generate(self.request)
        return out,calls
    def test_revision_and_evidence(self):
        result,calls=self.run_with(self.plan,self.draft,self.review)
        self.assertEqual(len(calls),3); self.assertEqual(len(result['report']['stages']),3)
        self.assertEqual(result['report']['matched_quotes'],1); self.assertIn('120',result['slides'][1]['source']);self.assertNotIn('999',str(result))
        self.assertEqual(len(result['slides']),5)
    def test_fallback_on_failure(self):
        result,_=self.run_with(self.plan,self.draft,ValueError('bad'))
        self.assertEqual(len(result['report']['stages']),2);self.assertTrue(result['report']['stage_warning']); self.assertEqual(result['slides'][1]['source'],'')
        self.assertTrue(any('999' in x['message'] for x in result['report']['warnings']))
    def test_reject_worse(self):
        result,_=self.run_with(self.plan,self.review,self.draft)
        self.assertTrue(result['report']['stage_warning']);self.assertEqual(result['slides'][1]['body'],'Выпуск 120 единиц')
    def test_invalid_outline(self):
        with self.assertRaises(ValueError):self.run_with({},self.draft,self.review)
    def test_evidence_no_fabricated_reference(self):
        raw=[{'fragment':'M99','quote':'Объём выпуска составил 120 единиц.'}];slides=[{'source':''}]
        self.assertEqual(pipeline.evidence(raw,slides,pipeline.chunks(self.material))[0]['source'],'')
    def test_count_and_layout(self):
        s=server.validate_slides({'slides':[{'heading':'Тема'},{'heading':'Сравнение','layout':'comparison','body':'Без разделителя'}]},5)
        w=pipeline.audit(s,'',5);self.assertTrue(any('Запрошено' in x['message'] for x in w));self.assertTrue(any('разделителя' in x['message'] for x in w))
if __name__=='__main__':unittest.main()
