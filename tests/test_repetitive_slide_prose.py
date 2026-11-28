import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline

BODY='Городская транспортная система связывает жилые районы с местами работы и учебы. Удобное расписание снижает время ожидания пассажиров и помогает распределять нагрузку между маршрутами в течение всего дня.'

def slide(body):
    return {'heading':'Транспорт','body':body,'layout':'body','notes':'','source':''}

class RepetitionTest(unittest.TestCase):
    def pairs(self,*bodies):
        return pipeline.repetitive_slide_pairs([slide('Обложка'),*[slide(b) for b in bodies]])
    def test_near_repeat(self):
        self.assertEqual(self.pairs(BODY,BODY.replace('Удобное','Согласованное')),[(2,3)])
    def test_exact_repeat(self):
        self.assertEqual(self.pairs(BODY,BODY),[(2,3)])
    def test_short(self):
        self.assertEqual(self.pairs('Первый короткий тезис','Первый короткий тезис'),[])
    def test_distinct_numbers(self):
        self.assertEqual(self.pairs(BODY+' Показатель 5%.',BODY+' Показатель 7%.'),[])
    def test_distinct_content(self):
        self.assertEqual(self.pairs(BODY,'Приготовление теста начинается с смешивания муки и воды. Затем требуется дать тесту отдохнуть перед дальнейшей обработкой и выпечкой в духовке.'),[])
    def test_audit(self):
        slides=[slide('Обложка'),slide(BODY),slide(BODY.replace('Удобное','Согласованное'))]
        self.assertTrue(any(w['slide']==3 and 'лексический повтор слайда 2' in w['message'] for w in pipeline.audit(slides,'',3)))
    def test_cover(self):
        self.assertEqual(pipeline.repetitive_slide_pairs([slide(BODY),slide(BODY)]),[])

if __name__=='__main__':unittest.main()
