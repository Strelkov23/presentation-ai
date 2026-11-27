import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline,server

class Evidence49(unittest.TestCase):
 def setUp(self):
  self.material='[Источник: A.txt]\nВыпуск составил 120 единиц.\n[Источник: B.txt]\nСпрос составил 90 единиц.\n[Источник: C.txt]\nЗапасы составили 45 единиц.'
  self.frags=pipeline.chunks(self.material)
  self.raw=[{'heading':'Доклад'},{'heading':'Выпуск','body':'Выпуск составил 120 единиц.','fragment':'M01','quote':'Выпуск составил 120 единиц.'},{'heading':'Спрос','body':'Спрос составил 90 единиц.','fragment':'M02','quote':'Спрос составил 90 единиц.'}]
 def deck(self,raw):return pipeline.evidence(raw,server.validate_slides({'slides':raw},5),self.frags)
 def test_no_source_swap(self):
  d=self.deck(self.raw);r=self.deck([*self.raw[:2],{'heading':'Запасы','body':'Запасы составили 45 единиц.','fragment':'M03','quote':'Запасы составили 45 единиц.'}]);self.assertEqual(pipeline.coverage(d,self.frags),pipeline.coverage(r,self.frags));self.assertFalse(pipeline.revision_safe(d,r,self.material,self.frags,3))
 def test_number_from_wrong_fragment(self):
  d=self.deck(self.raw);r=self.deck([*self.raw[:2],{**self.raw[2],'body':'Спрос составил 120 единиц.'}]);self.assertFalse(pipeline.unsupported_numbers(r,self.material));self.assertFalse(pipeline.revision_safe(d,r,self.material,self.frags,3));self.assertTrue(any('цитируемом фрагменте M02' in w['message'] for w in pipeline.audit(r,self.material,3)))
 def test_details(self):
  self.assertEqual(pipeline.source_details(self.deck(self.raw),self.frags),{'used_ids':['M01','M02'],'unused_ids':['M03'],'unused_documents':['C.txt']})
 def test_boundary_and_lossless(self):
  text='Содержательный абзац. '*30+'\n\n'+'Следующий абзац. '*42;windows=list(pipeline.fragment_windows(text));self.assertEqual(''.join(windows),text);self.assertTrue(all(0<len(w)<=900 for w in windows));self.assertTrue(windows[0].endswith('\n\n'))
 def test_long_word(self):
  text='x'*2200;self.assertEqual(''.join(pipeline.fragment_windows(text)),text);self.assertEqual([len(x) for x in pipeline.fragment_windows(text)],[900,900,400])
 def test_same_evidence_rewording(self):
  d=self.deck(self.raw);r=self.deck([*self.raw[:2],{**self.raw[2],'body':'90 единиц — объём спроса.'}]);self.assertTrue(pipeline.revision_safe(d,r,self.material,self.frags,3))
if __name__=='__main__':unittest.main()
