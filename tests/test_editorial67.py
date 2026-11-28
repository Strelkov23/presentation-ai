import json, sys, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pipeline, server

class EditorialGuidance(unittest.TestCase):
    def test_catalog_matches_renderer(self):
        renderer=(ROOT/'design.js').read_text(encoding='utf-8').lower()
        self.assertEqual(len(pipeline.EDITORIAL_FIELDS),20)
        for title,fields in pipeline.EDITORIAL_FIELDS:
            with self.subTest(title=title):
                self.assertIn("['"+"','".join(f.lower() for f in fields)+"']",renderer)
        self.assertIn('не додумывай',pipeline.editorial_guidance().lower())

    def test_guidance_at_each_stage(self):
        raw={'slides':[{'heading':'Доклад'},{'heading':'Методология исследования','body':'Объект: Заводы\nМетод: Сравнение\nДанные: Отчётность'}]}
        outline={'outline':[{'heading':'Доклад'},{'heading':'Методология исследования'}]}
        responses=iter([raw,outline,raw,raw])
        prompts=[]
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            instructions,data=payload['prompt'].split('\n',1)
            json.loads(data)
            prompts.append(instructions)
            return {'response':json.dumps(next(responses),ensure_ascii=False)}
        request={'topic':'Исследование','material':'Объект: Заводы\nМетод: Сравнение\nДанные: Отчётность','model':'local:7b','count':5}
        with patch.object(server,'local_api',side_effect=fake):
            draft=server.generate(request)
            result=server.generate({**request,'mode':'pipeline'})
        self.assertEqual(len(prompts),4)
        for prompt in prompts:
            self.assertIn(pipeline.editorial_guidance(),prompt)
        self.assertEqual(draft['slides'][1]['body'],raw['slides'][1]['body'])
        self.assertEqual(result['slides'][1]['body'],raw['slides'][1]['body'])
        self.assertEqual(result['slides'][1]['layout'],'body')

if __name__=='__main__':unittest.main()
