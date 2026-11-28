import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import server

class Refine(unittest.TestCase):
    def generate(self,second):
        calls=[]
        first=[{'heading':'Доклад'},{'heading':'Выпуск','body':'Выпуск 120 единиц'},{'heading':'Выпуск','body':'Выпуск 120 единиц'},{'heading':'Итоги','body':'Сведения'},{'heading':'Заключение','body':'Выводы'}]
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload)
            return {'response':json.dumps({'slides':first if len(calls)==1 else second})}
        with patch.object(server,'local_api',side_effect=fake):
            r=server.generate({'topic':'Доклад','material':'Выпуск 120 единиц. Спрос 90 единиц.','model':'local:7b','count':5,'mode':'refine'})
        self.assertEqual(len(calls),2)
        return r
    def test_accept(self):
        r=self.generate([{'heading':'Доклад'},{'heading':'Выпуск','body':'Выпуск 120 единиц'},{'heading':'Спрос','body':'Спрос 90 единиц'},{'heading':'Итоги','body':'Сведения'},{'heading':'Заключение','body':'Выводы'}])
        self.assertIn('Корректировка принята',r['report']['stages'])
        self.assertEqual(r['report']['numeric_coverage']['visible_values'],2)
    def test_reject(self):
        r=self.generate([{'heading':'Доклад'},{'heading':'Спрос','body':'Спрос 90 единиц'},{'heading':'Раздел','body':'Сведения'},{'heading':'Итоги','body':'Итог'},{'heading':'Заключение','body':'Выводы'}])
        self.assertIn('отклонена',r['report']['stage_warning'])
        self.assertEqual(r['report']['numeric_coverage']['visible'],['120'])
if __name__=='__main__':unittest.main()
