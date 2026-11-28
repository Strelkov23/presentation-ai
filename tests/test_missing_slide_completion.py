"""Integration regression for transactional continuation with simulated model responses."""
import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline
import server

class CompletionTest(unittest.TestCase):
    def setUp(self):
        self.plan={'outline':[{'heading':h,'purpose':'Объяснение','fragments':[]} for h in
            ('Городская среда','Транспорт','Жильё','Инфраструктура','Выводы')]}
        self.draft={'slides':[{'heading':'Городская среда','body':''},
            {'heading':'Транспорт','body':'Маршруты и доступность','notes':'Рассмотрим транспортную систему.'}]}
        self.suffix={'slides':[{'heading':'Жильё','layout':'body','body':'Организация районов'},
            {'heading':'Инфраструктура','layout':'body','body':'Социальные учреждения'},
            {'heading':'Выводы','layout':'body','body':'Связь элементов городской среды'}]}

    def run_model(self,mode,suffix,reason='stop'):
        calls=[]
        replies=([self.plan] if mode=='pipeline' else [])+[self.draft,suffix]
        queue=iter(replies)
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload)
            item=next(queue)
            if isinstance(item,Exception):raise item
            return {'response':json.dumps(item,ensure_ascii=False),'done':True,
                    'done_reason':reason if len(calls)==len(replies) else 'stop'}
        with patch.object(server,'local_api',side_effect=fake):
            result=server.generate({'topic':'Городская среда','model':'local:7b','mode':mode,'count':5})
        return result,calls

    def test_completion_both_modes(self):
        before=copy.deepcopy(self.draft)
        expected=server.validate_slides(self.draft,5)
        for mode,requests in [('pipeline',3),('refine',2)]:
            with self.subTest(mode=mode):
                result,calls=self.run_model(mode,self.suffix)
                self.assertEqual(len(calls),requests)
                self.assertEqual(len(result['slides']),5)
                self.assertEqual(result['slides'][:2],expected)
                self.assertEqual(result['slides'][2]['layout'],'body')
                status=result['report']['generation_result']
                self.assertEqual(status['selected_stage'],'Дополнение')
                self.assertTrue(status['count_complete'])
                self.assertEqual(status['response_status'],'reported_complete')
                self.assertEqual(status['completion'],{'preserved_slides':2,'appended_slides':3,'prefix_stage':'Черновик'})
                schema=calls[-1]['format']['properties']['slides']
                self.assertEqual((schema['minItems'],schema['maxItems']),(3,3))
                self.assertEqual(calls[-1]['options']['num_predict'],2000)
                self.assertIn('existing_content',calls[-1]['prompt'])
                self.assertIn('ровно 3 НОВЫХ',calls[-1]['prompt'])
        self.assertEqual(self.draft,before)

    def test_invalid_continuation_retains_prefix(self):
        wrong_count={'slides':self.suffix['slides'][:2]}
        repeated=copy.deepcopy(self.suffix);repeated['slides'][0]['body']='Маршруты и доступность'
        new_cover=copy.deepcopy(self.suffix);new_cover['slides'][0]['layout']='title'
        new_number=copy.deepcopy(self.suffix);new_number['slides'][0]['body']='Жильё для 999 семей'
        for mode in ('pipeline','refine'):
            for invalid in (wrong_count,repeated,new_cover,new_number,OSError('temporary')):
                with self.subTest(mode=mode,invalid=invalid):
                    result,calls=self.run_model(mode,invalid)
                    self.assertEqual(len(result['slides']),2)
                    self.assertEqual(result['slides'],server.validate_slides(self.draft,5))
                    self.assertEqual(result['report']['generation_result']['selected_stage'],'Черновик')
                    self.assertFalse(result['report']['generation_result']['count_complete'])
                    self.assertIn('error',result['report']['generation_metrics'][-1])

    def test_truncated_continuation_rejected(self):
        for mode in ('pipeline','refine'):
            with self.subTest(mode=mode):
                result,_=self.run_model(mode,self.suffix,'length')
                self.assertEqual(len(result['slides']),2)
                self.assertNotIn('completion',result['report']['generation_result'])

    def test_draft_only_stays_single_request(self):
        calls=[]
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload)
            return {'response':json.dumps(self.draft,ensure_ascii=False),'done':True,'done_reason':'stop'}
        with patch.object(server,'local_api',side_effect=fake):
            result=server.generate({'topic':'Городская среда','model':'local:7b','mode':'draft','count':5})
        self.assertEqual(len(calls),1)
        self.assertEqual(len(result['slides']),2)

if __name__=='__main__':unittest.main()
