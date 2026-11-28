import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import server

class DraftEvidence(unittest.TestCase):
    def generate(self,material):
        calls=[]
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload['prompt'])
            return {'response':json.dumps({'slides':[{'heading':'Доклад'},{'heading':'Результат','body':'Выпуск 120 единиц','fragment':'M01','quote':'Выпуск составил 120 единиц.'},{'heading':'Другой показатель','body':'Затраты 999 единиц','fragment':'M01','quote':'Выдуманная цитата'}]},ensure_ascii=False)}
        with patch.object(server,'local_api',side_effect=fake):
            r=server.generate({'topic':'Доклад','material':material,'task':'Поясните выводы','model':'local:7b','count':5})
        return r,calls
    def test_source_report(self):
        r,calls=self.generate('Выпуск составил 120 единиц.')
        self.assertIn('120',r['slides'][1]['source'])
        self.assertEqual(r['slides'][2]['source'],'')
        self.assertEqual(r['report']['coverage']['supported_slides'],1)
        self.assertTrue(any('999' in w['message'] for w in r['report']['warnings']))
        self.assertEqual(len(calls),1)
    def test_no_source(self):
        r,calls=self.generate('')
        self.assertFalse(any(s['source'] for s in r['slides']))
        self.assertTrue(any('Исходных документов нет' in w['message'] for w in r['report']['warnings']))
        self.assertIn('концептуальное объяснение',calls[0])
        self.assertEqual(r['report']['coverage']['total_fragments'],0)
if __name__=='__main__':unittest.main()
