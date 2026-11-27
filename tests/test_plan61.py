import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline,server

class Plan61(unittest.TestCase):
    def setUp(self):
        self.material='[Источник: A.txt]\nВыпуск составил 120 единиц.\n[Источник: B.txt]\nСпрос составил 90 единиц.'
        self.fragments=pipeline.chunks(self.material)
        self.plan={'outline':[{'heading':'Доклад','fragments':['M01']},{'heading':'Выпуск','fragments':['M01','M01','M99',{},2]},{'heading':'Спрос','fragments':['M02']}]}
        self.raw=[{'heading':'Доклад'},{'heading':'Выпуск','body':'Выпуск составил 120 единиц.','fragment':'M01','quote':'Выпуск составил 120 единиц.'},{'heading':'Спрос','body':'Спрос составил 90 единиц.','fragment':'M02','quote':'Спрос составил 90 единиц.'}]
    def deck(self,raw):
        return pipeline.evidence(raw,server.validate_slides({'slides':raw},3),self.fragments)
    def run_model(self,draft,review,plan=None):
        payloads=iter([plan or self.plan,{'slides':draft},{'slides':review}]);prompts=[]
        def fake(path,payload):
            prompts.append(json.loads('{'+payload['prompt'].split('\n{',1)[1]))
            return {'response':json.dumps(next(payloads),ensure_ascii=False)}
        out=pipeline.run('local','Доклад','',self.material,3,fake,server.validate_slides)
        return out,prompts
    def test_normalize(self):
        result=pipeline.normalize_outline(self.plan['outline'],self.fragments)
        self.assertEqual([x['fragments'] for x in result],[[],['M01'],['M02']])
        self.assertEqual(pipeline.normalize_outline([{'heading':'Обложка'},{'heading':'Тезис','fragments':'M01'}],self.fragments)[1]['fragments'],[])
    def test_aligned_and_prompt(self):
        out,prompts=self.run_model(self.raw,self.raw)
        self.assertEqual(out['report']['plan_alignment'],{'planned_slides':2,'aligned_slides':2,'unmatched_slides':[],'planned_fragments':2})
        self.assertEqual(prompts[1]['outline'][1]['fragments'],['M01'])
        self.assertEqual(prompts[2]['outline'],prompts[1]['outline'])
    def test_swap_rejected(self):
        swapped=[self.raw[0],self.raw[2],self.raw[1]]
        out,_=self.run_model(self.raw,swapped)
        self.assertEqual(out['slides'][1]['heading'],'Выпуск')
        self.assertIsNotNone(out['report']['stage_warning'])
    def test_correction_accepted(self):
        swapped=[self.raw[0],self.raw[2],self.raw[1]]
        out,_=self.run_model(swapped,self.raw)
        self.assertEqual(out['slides'][1]['heading'],'Выпуск')
        self.assertEqual(out['report']['plan_alignment']['aligned_slides'],2)
        self.assertIsNone(out['report']['stage_warning'])
    def test_missing_and_legacy(self):
        out,_=self.run_model(self.raw[:2],self.raw[:2])
        self.assertEqual(out['report']['plan_alignment']['unmatched_slides'],[3])
        out,_=self.run_model(self.raw,self.raw,{'outline':[{'heading':'Доклад'},{'heading':'Выпуск'},{'heading':'Спрос'}]})
        self.assertEqual(out['report']['plan_alignment']['planned_slides'],0)
    def test_number_relocation_and_multiplication(self):
        original=[self.raw[0],{**self.raw[1],'notes':'Прогноз 999.'},self.raw[2]]
        for changed in ([self.raw[0],self.raw[1],{**self.raw[2],'notes':'Прогноз 999.'}], [original[0],original[1],{**original[2],'notes':'Прогноз 999.'}]):
            self.assertEqual(pipeline.unsupported_numbers(self.deck(original),self.material),pipeline.unsupported_numbers(self.deck(changed),self.material))
            self.assertFalse(pipeline.revision_safe(self.deck(original),self.deck(changed),self.material,self.fragments,3))
        self.assertTrue(pipeline.revision_safe(self.deck(original),self.deck(self.raw),self.material,self.fragments,3))

if __name__=='__main__':unittest.main()
