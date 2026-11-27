import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline,server

class Evidence48(unittest.TestCase):
 def setUp(self):
  self.material='[Источник: Первый.txt]\nВыпуск составил 120 единиц.\n[Источник: Второй.txt]\nДоля составила 12,5 %.'
  self.frags=pipeline.chunks(self.material)
  self.raw=[{'heading':'Доклад'},{'heading':'Выпуск','body':'Выпуск составил 120 единиц.','fragment':'M01','quote':'Выпуск составил 120 единиц.'},{'heading':'Доля','body':'Доля составила 12.5%.','fragment':'M02','quote':'Доля составила 12,5 %.'}]
 def deck(self,raw):return pipeline.evidence(raw,server.validate_slides({'slides':raw},5),self.frags)
 def test_coverage(self):
  d=self.deck(self.raw);self.assertEqual(pipeline.coverage(d,self.frags),{'supported_slides':2,'content_slides':2,'distinct_quotes':2,'used_fragments':2,'total_fragments':2,'used_documents':2,'total_documents':2});self.assertFalse(pipeline.unsupported_numbers(d,self.material))
 def test_new_number(self):
  d=self.deck(self.raw);r=self.deck([*self.raw[:2],{**self.raw[2],'body':'Доля составила 99 %.'}]);self.assertFalse(pipeline.revision_safe(d,r,self.material,self.frags,3))
 def test_lost_evidence(self):
  d=self.deck(self.raw);r=self.deck([*self.raw[:2],{**self.raw[2],'quote':'несуществующая цитата'}]);self.assertFalse(pipeline.revision_safe(d,r,self.material,self.frags,3))
 def test_same_quote_reuse(self):
  d=self.deck(self.raw);r=self.deck([*self.raw[:2],{**self.raw[1],'heading':'Другое'}]);self.assertFalse(pipeline.revision_safe(d,r,self.material,self.frags,3));self.assertTrue(any('Повтор основного текста' in w['message'] for w in pipeline.audit(r,self.material,3)))
 def test_safe_revision(self):
  d=self.deck([*self.raw[:2],{**self.raw[2],'body':'Доля составила 99 %.'}]);r=self.deck(self.raw);self.assertTrue(pipeline.revision_safe(d,r,self.material,self.frags,3));self.assertFalse(pipeline.revision_safe(r,r[:2],self.material,self.frags,3))
if __name__=='__main__':unittest.main()
