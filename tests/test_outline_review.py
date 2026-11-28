"""Targeted review and topic-preservation tests, plus simulated pipeline calls."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline

def slide(heading,body='',notes='',layout='body'):
    return dict(heading=heading,body=body,notes=notes,source='',layout=layout)

class OutlineReviewTest(unittest.TestCase):
    def setUp(self):
        self.outline=[dict(heading=h,purpose=p) for h,p in [('Обложка','Тема'),('Городские транспортные маршруты','Раскрыть транспорт'),('Экологические последствия производства','Показать экологию'),('Выводы','Итог'),('Доступность образования','Показать доступность')]]
        self.deck=[slide('Обложка',layout='title'),slide('Городские маршруты','Транспортные маршруты'),slide('Развитие медицины','Лечение и профилактика'),slide('Выводы','Итог')]
    def test_alignment(self):
        r=pipeline.outline_content_report(self.outline,self.deck,5)
        self.assertEqual(r['matched_slides'],[2]);self.assertEqual(r['zero_overlap_slides'],[3]);self.assertEqual(r['unassessed_slides'],[4]);self.assertEqual(r['missing_slides'],[5])
    def test_lost_topic(self):
        revised=list(self.deck);revised[1]=slide('История искусства','Живопись')
        self.assertEqual(pipeline.outline_review_regressions(self.outline,self.deck,revised,5),[2])
    def test_partial_overlap_not_loss(self):
        revised=list(self.deck);revised[1]=slide('Маршруты','Общественный транспорт')
        self.assertEqual(pipeline.outline_review_regressions(self.outline,self.deck,revised,5),[])
    def test_improvement(self):
        revised=list(self.deck);revised[2]=slide('Экологические последствия','Производство');revised.append(slide('Доступность образования','Учебные учреждения'))
        self.assertEqual(pipeline.outline_review_regressions(self.outline,self.deck,revised,5),[])
        self.assertEqual(pipeline.outline_review_context(self.outline,revised,5)['targets'],[])
    def test_missing_former_topic(self):
        self.assertEqual(pipeline.outline_review_regressions(self.outline,self.deck,self.deck[:1],5),[2])
    def test_addressed_targets(self):
        r=pipeline.outline_review_context(self.outline,self.deck,5)['targets'];self.assertEqual([x['slide'] for x in r],[3,5]);self.assertTrue(r[0]['weak_lexical_match']);self.assertEqual(r[0]['planned_purpose'],'Показать экологию');self.assertTrue(r[1]['missing']);self.assertNotIn('current_heading',r[1])
    def test_unplanned_tail(self):
        r=pipeline.outline_review_context(self.outline[:2],self.deck[:2],5)['targets'];self.assertEqual([x['slide'] for x in r],[3,4,5]);self.assertTrue(all(x['missing'] and x['unplanned'] for x in r))
    def test_defect_target(self):
        r=pipeline.outline_review_context(self.outline,[*self.deck[:3],slide('Слайд 4')],5)['targets'];t=next(x for x in r if x['slide']==4);self.assertEqual(t['defects'],['empty_body','generic_heading'])
    def test_pipeline_preserves_topic(self):
        import server
        outline=self.outline[:]
        draft=[*self.deck,slide('Доступность образования','Учебные учреждения')]
        revised=[*draft]
        revised[1]=slide('История искусства','Живопись')
        calls=[]
        replies=iter([{'outline':outline},{'slides':draft},{'slides':revised}])
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload)
            return {'response':json.dumps(next(replies),ensure_ascii=False),'done':True,'done_reason':'stop'}
        with patch.object(server,'local_api',side_effect=fake):
            result=server.generate({'topic':'Городская среда','model':'local:7b','mode':'pipeline','count':5})
        self.assertEqual(len(calls),3)
        self.assertEqual(result['slides'][1]['heading'],draft[1]['heading'])
        self.assertIn('опорные слова',result['report']['stage_warning'])
        self.assertIn('review_targets',calls[-1]['prompt'])
        self.assertIn('Экологические последствия производства',calls[-1]['prompt'])

if __name__=='__main__':unittest.main()
