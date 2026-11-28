import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pipeline,server

class NumericCoverage(unittest.TestCase):
    def setUp(self):
        self.material='[Источник: Отчёт 2025.pdf]\n[Страница 7]\nВыпуск 120 единиц. Спрос 90 единиц. Запасы 30 единиц.'
    def deck(self,body,notes=''):
        return server.validate_slides({'slides':[{'heading':'Доклад'},{'heading':'Итоги','body':body,'notes':notes}]},5)
    def test_exact_coverage(self):
        r=pipeline.numeric_coverage(self.deck('Выпуск 120 единиц','Спрос 90 единиц'),self.material)
        self.assertEqual(r['visible'],['120'])
        self.assertEqual(r['notes_only'],['90'])
        self.assertEqual(r['absent'],['30'])
        self.assertEqual(r['source_values'],3)
        w=pipeline.audit(self.deck('Выпуск 120 единиц','Спрос 90 единиц'),self.material,2)
        self.assertTrue(any('только в заметках: 90' in x['message'] for x in w))
        self.assertTrue(any('не вошли в доклад: 30' in x['message'] for x in w))
    def test_revision_cannot_hide_numbers(self):
        self.assertFalse(pipeline.revision_safe(self.deck('Выпуск 120 единиц'),self.deck('Выпуск','120 единиц'),self.material,pipeline.chunks(self.material),2))
    def test_draft_report(self):
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            return {'response':json.dumps({'slides':[{'heading':'Доклад'},{'heading':'Итоги','body':'Выпуск 120 единиц','notes':'90 единиц'}]})}
        with patch.object(server,'local_api',side_effect=fake):
            r=server.generate({'topic':'Доклад','material':self.material,'model':'local:7b','count':5})
        self.assertEqual(r['report']['numeric_coverage']['visible_values'],1)
if __name__=='__main__':unittest.main()
