import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server,pipeline
class Variants(unittest.TestCase):
 def test_profiles_propagate(self):
  for profile in pipeline.PERSPECTIVES:
   with self.subTest(profile=profile):
    seen=[]
    def fake(path,payload=None):
     if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
     seen.append(payload);context=json.loads('{'+payload['prompt'].split('\n{',1)[1])
     self.assertEqual(context['presentation_focus'],pipeline.PERSPECTIVES[profile]);self.assertEqual(context['fragments'][0]['text'],'Данные подтверждены статьёй.')
     return {'response':json.dumps({'outline':[{'heading':profile}]} if len(seen)==1 else {'slides':[{'heading':profile},{'heading':'Данные','body':'Данные подтверждены статьёй.','fragment':'M01','quote':'Данные подтверждены статьёй.'}]},ensure_ascii=False)}
    with patch.object(server,'local_api',side_effect=fake):r=server.generate({'topic':'Тема','model':'local:7b','count':5,'material':'Данные подтверждены статьёй.','mode':'pipeline','perspective':profile})
    self.assertEqual(len(seen),3);self.assertEqual(r['report']['matched_quotes'],1)
 def test_reject_unknown(self):
  with patch.object(server,'models',return_value=['local:7b']):
   for mode,profile in [('pipeline','unknown'),('pipeline',[]),('draft','research')]:
    with self.assertRaises(ValueError):server.generate({'topic':'Тема','model':'local:7b','count':5,'mode':mode,'perspective':profile})
if __name__=='__main__':unittest.main()
