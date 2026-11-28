import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import server,pipeline

class StructuredResponse(unittest.TestCase):
    def test_exact_array_schema(self):
        for count in (5,10,15,20):
            for outline in (True,False):
                schema=pipeline.generation_schema(count,outline)
                name='outline' if outline else 'slides'
                arr=schema['properties'][name]
                self.assertEqual(arr['minItems'],count)
                self.assertEqual(arr['maxItems'],count)
                self.assertEqual(set(arr['items']['required']),set(arr['items']['properties']))
                self.assertFalse(arr['items']['additionalProperties'])
    def test_actual_payload(self):
        requests=[]
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            requests.append(payload)
            if 'outline' in payload['format']['properties']:
                return {'response':json.dumps({'outline':[{'heading':'Доклад'}]})}
            return {'response':json.dumps({'slides':[{'heading':'Доклад'},{'heading':'Тезис','body':'Выпуск 120 единиц'}]})}
        params={'topic':'Доклад','material':'Выпуск 120 единиц','model':'local:7b','count':5}
        with patch.object(server,'local_api',side_effect=fake):
            r=server.generate(params)
            server.generate({**params,'mode':'pipeline'})
        self.assertIn('видимый body',requests[0]['prompt'])
        self.assertIn('Ровно 5 слайдов',requests[0]['prompt'])
        self.assertEqual([next(iter(x['format']['properties'])) for x in requests],['slides','outline','slides','slides'])
        self.assertTrue(all(x['options']['num_ctx']==16384 for x in requests))
        self.assertTrue(any('Запрошено 5' in w['message'] for w in r['report']['warnings']))
if __name__=='__main__':unittest.main()
