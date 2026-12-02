import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import server,pipeline

class UniversalGenres(unittest.TestCase):
    def test_all_genres_and_pipeline(self):
        requests=[]
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            requests.append(payload)
            if 'outline' in payload['format']['properties']:
                return {'response':json.dumps({'outline':[{'heading':'Сказка'}]})}
            return {'response':json.dumps({'slides':[{'heading':'Сказка'},{'heading':'Герой','body':'Бумажный кораблик'}]})}
        params={'topic':'Сказка','model':'local:7b','count':5}
        with patch.object(server,'local_api',side_effect=fake):
            for genre in pipeline.GENRES:
                server.generate({**params,'genre':genre})
                self.assertIn(pipeline.genre_guidance(genre),requests[-1]['prompt'])
                self.assertEqual(json.loads(requests[-1]['prompt'].split('\n',1)[1])['genre'],genre)
            server.generate({**params,'genre':'story','mode':'pipeline'})
            for req in requests[-3:]:
                self.assertIn(pipeline.genre_guidance('story'),req['prompt'])
            with self.assertRaises(ValueError):server.generate({**params,'genre':'invalid'})
    def test_catalog(self):
        cases=json.loads((ROOT/'benchmarks/universal_cases.json').read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(cases),7)
        self.assertEqual(len({c['id'] for c in cases}),len(cases))
        self.assertTrue(all(c['genre'] in pipeline.GENRES for c in cases))
        html=(ROOT/'index.html').read_text(encoding='utf-8')
        for genre in pipeline.GENRES:self.assertIn('value="'+genre+'"',html)
if __name__=='__main__':unittest.main()
