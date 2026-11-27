from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pipeline
import server


class NumericEvidence(unittest.TestCase):
    def test_units_and_signs(self):
        self.assertEqual(pipeline.number_tokens('−1 250,5 %; +7 процентов; 4 п. п.; 8 процентных пунктов; 0'),
                         {'-1250.5%', '7%', '4 п.п.', '8 п.п.', '0'})

    def test_metadata(self):
        material = '[Источник: Отчёт 2025.pdf]\n[Страница 15]\n[Лист: 900]\nСнижение на −12%.'
        self.assertEqual(pipeline.material_numbers(material), {'-12%'})

    def test_quote_level_and_review(self):
        quote = 'План составляет 100 единиц.'
        material = quote + ' Выпуск составил 90 единиц.'
        def deck(value):
            raw = [{'heading':'Доклад'}, {'heading':'План', 'body':value, 'fragment':'M01', 'quote':quote}]
            return pipeline.evidence(raw, server.validate_slides({'slides':raw}, 3), pipeline.chunks(material))
        before, after = deck('100 единиц'), deck('90 единиц')
        self.assertTrue(any('В выбранной цитате' in w['message'] for w in pipeline.audit(after, material, 2)))
        self.assertFalse(pipeline.revision_safe(before, after, material, pipeline.chunks(material), 2))

    def test_generated_attribution_in_notes(self):
        quote = 'Установлено снижение на −12%.'
        material = '[Источник: ' + 'А'*100 + ' 2025.pdf]\n[Страница 215]\n' + quote
        raw = [{'heading':'Доклад'}, {'heading':'Снижение', 'body':quote, 'fragment':'M01', 'quote':quote}]
        slides = pipeline.evidence(raw,server.validate_slides({'slides':raw},3),pipeline.chunks(material))
        self.assertIn('2025',slides[1]['notes'])
        self.assertEqual(pipeline.unsupported_numbers(slides,material),set())
        slides[1]['notes'] = 'Прогноз на 2040 год.' + slides[1]['notes']
        self.assertEqual(pipeline.unsupported_numbers(slides,material),{'2040'})
