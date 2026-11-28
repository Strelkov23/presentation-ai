import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline

class StructuredQualityTest(unittest.TestCase):
    def test_numeric_signature(self):
        for a,b in [('+5%','5%'),('5%','-5%'),('5% 5%','5%'),('5 п.п.','5%')]:
            with self.subTest(a=a,b=b):
                self.assertNotEqual(pipeline.repetition_numeric_signature(a),pipeline.repetition_numeric_signature(b))
        self.assertEqual(pipeline.repetition_numeric_signature('−1 234,5%'),pipeline.repetition_numeric_signature('-1234.5%'))
    def test_layout(self):
        for layout,body,expected in [('comparison','А\n---\nБ\n---\nВ',True),('comparison','А\n---\nБ',False),('process','А | Б\nВ',True),('process','А | Б\nВ | Г',False)]:
            with self.subTest(layout=layout,body=body):
                slides=[{'heading':'Обложка','layout':'title','body':'','notes':'','source':''},{'heading':'Тезис','layout':layout,'body':body,'notes':'','source':''}]
                warnings=pipeline.audit(slides,'',2)
                found=any('Сравнение требует' in w['message'] or 'структуры этапов' in w['message'] for w in warnings)
                self.assertEqual(found,expected)
if __name__=='__main__':unittest.main()
