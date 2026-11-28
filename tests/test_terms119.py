import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server,pipeline
class RequiredTerms(unittest.TestCase):
    def test_exact_coverage(self):
        slides=[dict(heading='Выпуск',body='',notes=''),dict(heading='Пример',body='Конечный спрос и учёт',notes='Выпуск')]
        terms=pipeline.required_terms('Выпуск\nКонечный спрос\nучет\nУчёт\nПлан')
        r=pipeline.term_coverage(slides,terms)
        self.assertEqual(r['visible'],['Конечный спрос','учет'])
        self.assertEqual(r['notes_only'],['Выпуск'])
        self.assertEqual(r['absent'],['План'])
    def test_refine(self):
        calls=[]
        tail=[{'heading':'Методика','body':'Определение показателя'},{'heading':'Контекст','body':'Условия наблюдения'},{'heading':'Выводы','body':'Необходима проверка источника'}]
        first=[{'heading':'Доклад'},{'heading':'Данные','body':'Выпуск 64 человека'},*tail]
        second=[{'heading':'Доклад'},{'heading':'Данные','body':'Выпуск 64 человека\nКонечный спрос'},*tail]
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload)
            return {'response':json.dumps({'slides':first if len(calls)==1 else second})}
        with patch.object(server,'local_api',side_effect=fake):
            r=server.generate(dict(topic='Доклад',model='local:7b',count=5,mode='refine',material='Выпуск 64 человека',required_terms='Выпуск\nКонечный спрос'))
        self.assertEqual(len(calls),2)
        self.assertEqual(r['report']['term_coverage']['visible'],['Выпуск','Конечный спрос'])
        self.assertIn('required_terms',calls[1]['prompt'])
    def test_limit(self):
        with self.assertRaises(ValueError):pipeline.required_terms('\n'.join(str(i) for i in range(13)))
if __name__=='__main__':unittest.main()
