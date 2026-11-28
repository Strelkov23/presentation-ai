import json,sys,unittest,urllib.error
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
class Retry(unittest.TestCase):
    def generate(self,first,mode='refine',second=None):
        calls=[]
        good={'response':json.dumps({'slides':[{'heading':'Доклад'},{'heading':'Данные','body':'Выборка 64 человека'}]})}
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload)
            value=first if len(calls)==1 else (good if second is None else second)
            if isinstance(value,Exception):raise value
            return value
        params={'topic':'Доклад','material':'Выборка 64 человека','model':'local:7b','count':5,'mode':mode}
        with patch.object(server,'local_api',side_effect=fake):
            try:return server.generate(params),calls
            except (ValueError,OSError) as e:return e,calls
    def test_bad_json(self):
        r,calls=self.generate({'response':'not json'})
        self.assertEqual(len(calls),2)
        self.assertIn('Повтор черновика',r['report']['stages'])
        self.assertIn('error',r['report']['generation_metrics'][0])
        self.assertIn('не выполнялась',r['report']['stage_warning'])
    def test_temporary_transport(self):
        r,calls=self.generate(urllib.error.HTTPError('',503,'',{},None))
        self.assertEqual(len(calls),2)
        self.assertEqual(r['report']['numeric_coverage']['visible'],['64'])
    def test_no_retry_draft_or_permanent_error(self):
        for first,mode in [({'response':'bad'},'draft'),(urllib.error.HTTPError('',404,'',{},None),'refine')]:
            r,calls=self.generate(first,mode)
            self.assertIsInstance(r,Exception)
            self.assertEqual(len(calls),1)
    def test_retry_limit(self):
        r,calls=self.generate({'response':'bad'},second={'response':'bad'})
        self.assertIsInstance(r,ValueError)
        self.assertEqual(len(calls),2)
if __name__=='__main__':unittest.main()
