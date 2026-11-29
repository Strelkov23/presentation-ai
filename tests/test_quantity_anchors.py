"""Explicit quantity units and source anchors: bounded lexical checks."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline
import server

class QuantityAnchors(unittest.TestCase):
    def setUp(self):
        self.material='[Источник: A.txt]\nВыпуск составил 120 тонн. Стоимость составила 5 млн рублей.\n[Источник: B.txt]\nСпрос составил 90 тонн. Изменение составило -5%.'
        self.fragments=pipeline.chunks(self.material)
        self.raw=[{'heading':'Доклад'},
            {'heading':'Выпуск','body':'Выпуск составил 120 тонн.','fragment':'M01','quote':'Выпуск составил 120 тонн.'},
            {'heading':'Спрос','body':'Спрос составил 90 тонн.','fragment':'M02','quote':'Спрос составил 90 тонн.'}]
    def deck(self,raw):
        return pipeline.evidence(raw,server.validate_slides({'slides':raw},5),self.fragments)
    def test_tokens(self):
        self.assertEqual(pipeline.quantity_tokens('120 тонн; 120 кг; 5 млн рублей; −5 процентов; 2,5 п. п.; 1 200 единиц'),
            {('120','','т'),('120','','кг'),('5','млн','руб.'),('-5','','%'),('2.5','','п.п.'),('1200','','ед.')})
        self.assertEqual(pipeline.quantity_tokens('2025 год; 120; код A120 кг'),set())
        self.assertEqual(pipeline.quantity_tokens('120 килограммов'),pipeline.quantity_tokens('120 кг'))
    def test_wrong_unit_and_correction(self):
        original=self.deck(self.raw)
        raw=[self.raw[0],{**self.raw[1],'body':'Выпуск составил 120 кг.'},self.raw[2]]
        wrong=self.deck(raw)
        self.assertEqual(pipeline.numeric_coverage(original,self.material)['visible'],pipeline.numeric_coverage(wrong,self.material)['visible'])
        self.assertTrue(pipeline.quantity_conflicts(wrong,self.fragments))
        self.assertFalse(pipeline.revision_safe(original,wrong,self.material,self.fragments,3))
        self.assertTrue(pipeline.revision_safe(wrong,original,self.material,self.fragments,3))
        self.assertTrue(any('расхождение единиц' in w['message'] for w in pipeline.audit(wrong,self.material,3)))
    def test_source_and_heading_association(self):
        original=self.deck(self.raw)
        swapped=self.deck([self.raw[0],{**self.raw[2],'heading':'Выпуск'},{**self.raw[1],'heading':'Спрос'}])
        self.assertFalse(pipeline.revision_safe(original,swapped,self.material,self.fragments,3))
        rephrased=self.deck([self.raw[0],{**self.raw[1],'body':'Объём выпуска — 120 тонн.'},self.raw[2]])
        self.assertTrue(pipeline.revision_safe(original,rephrased,self.material,self.fragments,3))
        moved_to_notes=self.deck([self.raw[0],{**self.raw[1],'body':'Выпуск 120','notes':'120 тонн'},self.raw[2]])
        self.assertFalse(pipeline.revision_safe(original,moved_to_notes,self.material,self.fragments,3))
    def test_scale_and_sign(self):
        raw=[self.raw[0],{'heading':'Стоимость','body':'Стоимость составила 5 млрд рублей.','fragment':'M01','quote':'Стоимость составила 5 млн рублей.'},
            {'heading':'Динамика','body':'Изменение составило +5%.','fragment':'M02','quote':'Изменение составило -5%.'}]
        self.assertEqual(len(pipeline.quantity_conflicts(self.deck(raw),self.fragments)),2)
    def test_bare_number_no_inferred_unit(self):
        material='Измеренное значение равно 120.'
        fragments=pipeline.chunks(material)
        raw=[self.raw[0],{'heading':'Измерение','body':'Измерено 120 кг.','fragment':'M01','quote':material}]
        deck=pipeline.evidence(raw,server.validate_slides({'slides':raw},5),fragments)
        self.assertEqual(pipeline.quantity_conflicts(deck,fragments),set())
if __name__=='__main__':unittest.main()
