import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import server

class Task74(unittest.TestCase):
    def test_task_separate_from_evidence(self):
        requests=[]
        slides={'slides':[{'heading':'Доклад'},{'heading':'Итоги','body':'Выпуск 999 единиц','fragment':'M01','quote':'Выпуск 999 единиц'}]}
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            instructions,data=payload['prompt'].split('\n',1)
            data=json.loads(data);requests.append((instructions,data))
            response={'outline':[{'heading':'Доклад'},{'heading':'Итоги','fragments':['M01']}]} if len(requests)==2 else slides
            return {'response':json.dumps(response,ensure_ascii=False)}
        params={'topic':'Доклад','material':'Выпуск составил 120 единиц.','task':'Не используй пример 999 единиц как факт.','model':'local:7b','count':5}
        with patch.object(server,'local_api',side_effect=fake):
            server.generate(params)
            out=server.generate({**params,'mode':'pipeline'})
            for invalid in [None,42,'x'*1201]:
                with self.assertRaises(ValueError):server.generate({**params,'task':invalid})
        self.assertEqual(len(requests),4)
        for instructions,data in requests:
            self.assertEqual(data['task'],params['task'])
            self.assertNotIn('999',json.dumps(data.get('fragments',data.get('material')),ensure_ascii=False))
        self.assertEqual(out['slides'][1]['source'],'')
        self.assertTrue(any('999' in w['message'] for w in out['report']['warnings']))

if __name__=='__main__':unittest.main()
