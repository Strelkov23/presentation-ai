import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server,pipeline
class ModelCleanup(unittest.TestCase):
    def test_markup(self):
        slides=server.validate_slides({'slides':[{'heading':'# Доклад'},{'heading':'Основные тезисы','body':'**Выборка 64 человека**\nДлительность 14 дней','notes':'**Заметки**'},{'heading':'Сопоставление','layout':'comparison','body':'**Группа А**\n32 человека\n---\n**Группа Б**\n32 человека'}]},5)
        self.assertEqual(slides[0]['heading'],'Доклад')
        self.assertEqual(slides[1]['heading'],'Выборка 64 человека')
        self.assertEqual(slides[1]['body'],'Выборка 64 человека\nДлительность 14 дней')
        self.assertEqual(slides[1]['notes'],'**Заметки**')
        self.assertIn('\n---\n',slides[2]['body'])
        self.assertEqual(pipeline.number_tokens(slides[1]['body']),{'64','14'})
    def test_no_invented_or_duplicate_headings(self):
        slides=server.validate_slides({'slides':[{'heading':'Длинный исходный тезис'},{'heading':'Основные тезисы','body':'Длинный исходный тезис'},{'heading':'Информация','body':'Кратко'}]},5)
        self.assertEqual(slides[1]['heading'],'Основные тезисы')
        self.assertEqual(slides[2]['heading'],'Информация')
        self.assertEqual(pipeline.clean_model_markup('a**2 + b**2'),'a**2 + b**2')
if __name__=='__main__':unittest.main()
