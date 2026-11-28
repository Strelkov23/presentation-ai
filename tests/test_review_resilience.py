import sys, unittest, json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

class ReviewResilience(unittest.TestCase):
    def setUp(self):
        self.params={'model':'local:7b','topic':'Природа','count':5}
        self.outline={'outline':[{'heading':f'Понятие {i}','purpose':'Объяснение','fragments':[]} for i in range(5)]}
        self.draft={'slides':[{'heading':'Природа'},{'heading':'Среда обитания','body':'Лес и водоёмы'}]}
        self.revision={'slides':[{'heading':'Природа'},{'heading':'Среда обитания','body':'Лес и водоёмы'},{'heading':'Растения','body':'Условный пример: рост дерева'},{'heading':'Животные','body':'Условный пример: жизнь птицы'},{'heading':'Выводы','body':'Различаются условия среды'}]}
    def run_case(self,mode,review):
        queue=[{'response':json.dumps(self.draft)}]
        if mode=='pipeline':queue.insert(0,{'response':json.dumps(self.outline)})
        queue.append(review)
        calls=[]
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(path)
            item=queue.pop(0)
            if isinstance(item,Exception):raise item
            return item
        with patch.object(server,'local_api',side_effect=fake):
            result=server.generate({**self.params,'mode':mode})
        self.assertEqual(len(result['slides']),2)
        self.assertEqual(len(calls),3 if mode=='pipeline' else 2)
        self.assertTrue(result['report']['stage_warning'])
        self.assertEqual(result['report']['generation_metrics'][-1]['stage'],'Дополнение')
        return result['report']
    def test_incomplete_review(self):
        for mode in ('pipeline','refine'):
            with self.subTest(mode=mode):
                r=self.run_case(mode,{'response':json.dumps(self.revision),'done_reason':'length'})
                self.assertIn('незавершён',r['stage_warning'])
                self.assertIn('error',r['generation_metrics'][-1])
    def test_bad_review(self):
        for mode in ('pipeline','refine'):
            for review in ([], {'response':'invalid'}, OSError('unavailable')):
                with self.subTest(mode=mode,review=review):
                    r=self.run_case(mode,review)
                    self.assertIn('error',r['generation_metrics'][-1])
if __name__=='__main__':unittest.main()
