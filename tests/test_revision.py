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
    def test_incomplete(self):
        with self.assertRaises(ValueError):
            self.revise('Текст','Правка',done_reason='length')
    def test_limit(self):
        with self.assertRaises(ValueError):
            self.revise('Текст','x'*501)
if __name__=='__main__':unittest.main()
