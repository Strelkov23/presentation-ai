import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pipeline

def slide(heading,body='',notes='',layout='body'):
    return {'heading':heading,'body':body,'notes':notes,'source':'','layout':layout}

class ContentDiagnosticsTest(unittest.TestCase):
    def test_defects_and_regression(self):
        title=slide('Обложка',layout='title')
        long='Городская транспортная система связывает жилые районы с местами работы и учебы.'
        clean=[title,slide('Транспортная доступность',long,'Объяснение для докладчика'),slide('Развитие маршрутов','Описание маршрутов')]
        flawed=[title,slide('Слайд 2',''),slide('Развитие маршрутов',long,long)]
        self.assertEqual(pipeline.content_defects(clean)['copied_notes'],[])
        defects=pipeline.content_defects(flawed)
        self.assertEqual(defects['empty_body'],[2])
        self.assertEqual(defects['generic_heading'],[2])
        self.assertEqual(defects['copied_notes'],[3])
        self.assertEqual(set(pipeline.content_regressions(clean,flawed)),{'empty_body','generic_heading','copied_notes'})
        self.assertEqual(pipeline.content_regressions(flawed,clean),[])
        self.assertFalse(pipeline.revision_safe(clean,flawed,'',[],3))
    def test_title_and_structure(self):
        t='Как устроен городской транспорт'
        deck=[slide('Обложка',layout='title'),slide(t,t),slide('Сравнение','А\n---\nБ\n---\nВ',layout='comparison'),slide('Этапы','А | Б\nВ',layout='process')]
        defects=pipeline.content_defects(deck)
        self.assertEqual(defects['title_only'],[2])
        self.assertEqual(defects['invalid_structure'],[3,4])
        self.assertTrue(any(w['slide']==2 and 'повторяет заголовок' in w['message'] for w in pipeline.audit(deck,'',4)))
    def test_outline(self):
        outline=[{'heading':h} for h in ('Обложка','Городские транспортные маршруты','Экологические последствия производства','Выводы','Доступность образования')]
        deck=[slide('Обложка',layout='title'),slide('Городские маршруты','Транспортные маршруты'),slide('Развитие медицины','Лечение и профилактика'),slide('Выводы','Итог')]
        report=pipeline.outline_content_report(outline,deck,5)
        self.assertEqual(report['matched_slides'],[2])
        self.assertEqual(report['unmatched_slides'],[3])
        self.assertEqual(report['unassessed_slides'],[4])
        self.assertEqual(report['missing_slides'],[5])
        self.assertEqual(report['assessed_slides'],2)

if __name__=='__main__':unittest.main()
