"""Generation budgets and recovery of valid but incomplete model responses."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline
import server

class GenerationBudgetTest(unittest.TestCase):
    def test_budget(self):
        for count,output in [(5,6000),(10,6000),(15,9000),(20,12000)]:
            with self.subTest(count=count):
                options=pipeline.generation_options(count)
                self.assertEqual(options['num_predict'],output)
                self.assertEqual(options['num_ctx'],16384)
                self.assertEqual(pipeline.generation_options(count,outline=True)['num_predict'],3000)
        self.assertEqual(pipeline.generation_options(20,prompt_chars=20000)['num_ctx'],24576)
        self.assertEqual(pipeline.generation_options(20,prompt_chars=40000)['num_ctx'],32768)
        self.assertEqual(pipeline.generation_options(20,prompt_chars=100000)['num_ctx'],32768)
        self.assertEqual(pipeline.generation_options(5,temperature=.1)['temperature'],.1)
        with self.assertRaises(ValueError):pipeline.generation_options(100)

    def test_report_distinguishes_retained_result(self):
        first=pipeline.generation_metrics({'done_reason':'length','eval_count':6000,'total_duration':1200000000},'Черновик',{'num_ctx':16384,'num_predict':6000})
        second=pipeline.generation_metrics({'done_reason':'stop','done':True},'Корректировка',{'num_ctx':24576,'num_predict':9000})
        self.assertEqual(first['requested_num_ctx'],16384)
        self.assertEqual(first['requested_num_predict'],6000)
        self.assertEqual(first['eval_count'],6000)
        self.assertEqual(first['total_duration_seconds'],1.2)
        self.assertNotIn('eval_count',second)
        self.assertNotIn('requested_num_ctx',pipeline.generation_metrics({},'X'))
        self.assertEqual(pipeline.generation_metrics({'eval_count':False},'X'),{'stage':'X'})
        accepted=pipeline.generation_result_status([first,second],'Корректировка',5,5)
        self.assertEqual(accepted['response_status'],'reported_complete')
        self.assertEqual(accepted['other_incomplete_stages'],['Черновик'])
        retained=pipeline.generation_result_status([first,second],'Черновик',4,5)
        self.assertEqual(retained['response_status'],'incomplete')
        self.assertFalse(retained['count_complete'])
        self.assertEqual(pipeline.generation_result_status([],'X',5,5)['response_status'],'unknown')
        self.assertEqual(pipeline.generation_result_status([{'stage':'X','done':False,'done_reason':'stop'}],'X',5,5)['response_status'],'incomplete')
        self.assertEqual(pipeline.generation_result_status([{'stage':'X','done':True,'done_reason':'other'}],'X',5,5)['response_status'],'unknown')
        self.assertTrue(pipeline.generation_warning([first,second]))
        self.assertFalse(pipeline.generation_warning([second]))

    def test_incomplete_clean_draft_is_repaired(self):
        plan={'slides':[{'heading':'Городская среда'},
                        {'heading':'Транспорт','body':'Маршруты и доступность'},
                        {'heading':'Жильё','body':'Организация районов'},
                        {'heading':'Инфраструктура','body':'Социальные учреждения'},
                        {'heading':'Выводы','body':'Связь элементов городской среды'}]}
        for mode,reason in [('refine','length'),('draft','length'),('refine','stop')]:
            with self.subTest(mode=mode,reason=reason):
                calls=[]
                def fake(path,payload=None):
                    if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
                    calls.append(payload)
                    return {'response':json.dumps(plan,ensure_ascii=False),
                            'done':True,'done_reason':reason if len(calls)==1 else 'stop'}
                with patch.object(server,'local_api',side_effect=fake):
                    out=server.generate({'topic':'Городская среда','model':'local:7b','mode':mode,'count':5})
                expected=2 if mode=='refine' and reason=='length' else 1
                self.assertEqual(len(calls),expected)
                self.assertEqual(len(out['slides']),5)
                if expected==2:self.assertIn('Корректировка принята',out['report']['stages'])
                self.assertEqual(calls[0]['options']['num_predict'],6000)
                status=out['report']['generation_result']
                self.assertEqual(status['actual_slides'],5)
                self.assertTrue(status['count_complete'])
                self.assertEqual(status['selected_stage'],'Корректировка' if expected==2 else 'Черновик')
                self.assertEqual(status['response_status'],'incomplete' if mode=='draft' and reason=='length' else 'reported_complete')

if __name__=='__main__':unittest.main()
