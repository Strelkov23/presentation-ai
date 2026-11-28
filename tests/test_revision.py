import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

class RevisionTest(unittest.TestCase):
    def revise(self,original,after,**extra):
        data={'model':'local:7b','instruction':'Уточни формулировку','original':original,'limit':500}
        with patch.object(server,'models',return_value=['local:7b']),patch.object(server,'local_api',return_value={'response':json.dumps({'text':after}),'done':True,**extra}) as call:
            result=server.revise_text(data)
            self.assertEqual(call.call_count,1)
            return result
    def test_allowed(self):
        self.assertEqual(self.revise('Выпуск вырос на +5%.','Рост выпуска: +5%.')['text'],'Рост выпуска: +5%.')
    def test_numbers_and_structure(self):
        for before,after in [('Рост +5%','Рост -5%'),('Рост 5%','Рост 5'),('Рост 5%','Рост 5%, затем 7%'),('1,5 млн','15 млн'),('Срок | 5 дней','Срок: 5 дней'),('А\n---\nБ','А и Б')]:
            with self.subTest(before=before,after=after),self.assertRaises(ValueError):
                self.revise(before,after)
    def test_structured_integrity(self):
        cases=[
            ('Выпуск 1 234,5%', 'Показатель 1234.5 процентов', True),
            ('−5 п.п.', '-5 процентных пунктов', True),
            ('А | 15\nБ | 20', 'А | 20\nБ | 15', False),
            ('А | 15\nБ | 20', 'А | 15\nБ | 20', True),
            ('А | 15\nБ | 20', 'А 15 |\nБ | 20', False),
            ('А | Б\nВ | Г', 'А | Б | В\nГ', False),
            ('А\n---\nБ\nВ', 'А\nБ\n---\nВ', False),
            ('А\n---\nБ', 'Первая группа\n---\nВторая группа', True),
            ('5%', '5 п.п.', False),
            ('5‰', '5%', False),
            ('+5', '5', False),
            ('А | Б\nВ | Г', 'А | Б\nВ | ', False),
            ('Числа 5 и 7', 'Значения 7 и 5', False),
            ('Условный пример', 'Уточнённый условный пример', True),
            ('1\u202f234,5', '1234.5', True),
            ('А | 15\nБ | 20', 'А | 15 20\nБ | текст', False),
            ('CO2', 'CO3', False),
            ('рост+5%', 'рост-5%', False),
            ('Форма B2', 'Документ B2', True),
            ('H2O', 'H2O', True)
        ]
        for before,after,allowed in cases:
            with self.subTest(before=before,after=after):
                if allowed:
                    self.assertEqual(self.revise(before,after)['text'],after)
                else:
                    with self.assertRaises(ValueError):self.revise(before,after)
    def test_incomplete(self):
        with self.assertRaises(ValueError):
            self.revise('Текст','Правка',done_reason='length')
    def test_limit(self):
        with self.assertRaises(ValueError):
            self.revise('Текст','x'*501)
if __name__=='__main__':unittest.main()
