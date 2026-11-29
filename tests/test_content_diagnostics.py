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
    def test_short_duplicates_and_moved_repetition(self):
        title=slide('Обложка',layout='title')
        a=slide('Первый','Учёт объёма выпуска')
        b=slide('Второй','  УЧЁТ объёма выпуска  ')
        c=slide('Третий','Сопоставление ресурсов')
        d=slide('Четвёртый','Оценка спроса')
        clean=[title,a,c,d]
        old=[title,a,b,c]
        moved=[title,a,c,b]
        self.assertEqual(pipeline.duplicate_body_pairs(old),[(2,3)])
        self.assertEqual(pipeline.content_defects(old)['repeated_body'],[3])
        self.assertFalse(pipeline.revision_safe(clean,old,'',[],4))
        self.assertFalse(pipeline.revision_safe(old,moved,'',[],4))
        self.assertTrue(pipeline.revision_safe(old,clean,'',[],4))
        targets=pipeline.outline_review_context([],old,4)['targets']
        self.assertEqual(next(row for row in targets if row['slide']==3)['repeats_slides'],[2])

    def test_substantial_rows_only(self):
        title=slide('Обложка',layout='title')
        row1='Единая система учёта связывает исходные данные предприятий с производственными планами.'
        row2='Согласование ресурсов позволяет выявить несоответствие между потребностями и доступными мощностями.'
        row3='Результаты анализа используются для корректировки будущих решений на уровне организации.'
        row4='Для контроля показателей важно различать методологию расчёта и период наблюдения.'
        original=[title,slide('Связь',row1+'\n'+row2),slide('Контроль',row3+'\n'+row4)]
        repeated=[*original,slide('Повтор',row1+'\n'+row2+'\n'+row3)]
        self.assertEqual(pipeline.repeated_thesis_rows(repeated),{4:[2,3]})
        self.assertEqual(pipeline.content_defects(repeated)['repeated_theses'],[4])
        self.assertTrue(any(w['slide']==4 and 'существенных тезисов' in w['message'] for w in pipeline.audit(repeated,'',4)))
        partial=[title,original[1],slide('Новая тема',row1+'\n'+row4)]
        self.assertEqual(pipeline.repeated_thesis_rows(partial),{})
        signed=[title,slide('План','Изменение составило +5%'),slide('Факт','Изменение составило -5%')]
        self.assertEqual(pipeline.duplicate_body_pairs(signed),[])
        structured=[title,original[1],slide('Этапы',row1+'\n'+row2,layout='process')]
        self.assertEqual(pipeline.repeated_thesis_rows(structured),{})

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
