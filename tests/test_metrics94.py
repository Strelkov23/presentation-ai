import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import server,pipeline

class GenerationMetrics(unittest.TestCase):
    def test_metrics_and_truncation(self):
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            self.assertIn('Ровно 5 слайдов',payload['prompt'])
            return {'response':json.dumps({'slides':[{'heading':'Доклад'},{'heading':'Тезис','body':'Описание'}]}),'done':True,'done_reason':'length','eval_count':250,'prompt_eval_count':100,'total_duration':1200000000}
        with patch.object(server,'local_api',side_effect=fake):
            r=server.generate({'topic':'Доклад','model':'local:7b','count':5})
        self.assertEqual(r['report']['generation_metrics'],[{'stage':'Черновик','requested_num_predict':6000,'requested_num_ctx':16384,'done_reason':'length','prompt_eval_count':100,'eval_count':250,'total_duration_seconds':1.2,'done':True}])
        self.assertTrue(any('лимита генерации' in w['message'] for w in r['report']['warnings']))
    def test_optional_metrics(self):
        self.assertEqual(pipeline.generation_metrics({'eval_count':True,'total_duration':-1},'План'),{'stage':'План'})
        self.assertFalse(pipeline.generation_warning([{'stage':'План'}]))
    def test_pipeline_metrics(self):
        replies=iter([{'outline':[{'heading':'Доклад'}]},{'slides':[{'heading':'Доклад'}]},{'slides':[{'heading':'Доклад'}]}])
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            return {'response':json.dumps(next(replies)),'done_reason':'stop','eval_count':20}
        with patch.object(server,'local_api',side_effect=fake):
            r=server.generate({'topic':'Доклад','model':'local:7b','count':5,'mode':'pipeline'})
        self.assertEqual([x['stage'] for x in r['report']['generation_metrics']],['План','Черновик','Дополнение'])
if __name__=='__main__':unittest.main()
