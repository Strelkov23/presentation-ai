"""Verify topic-aware offline outlines without requiring a browser or model."""
import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class OfflineOutlineTest(unittest.TestCase):
    def test_genre_specific_headings(self):
        source = (ROOT / 'app.js').read_text(encoding='utf-8')
        start = source.index('function offlineOutlineSections(')
        end = source.index('function extractiveDeck(', start)
        cases = {
            'Сказка о путешествии бумажного кораблика': 'Завязка',
            'Как организовать резервные копии личных файлов': 'Цель и подготовка',
            'Концепция выставки о свете и тени': 'Замысел',
            'Введение в межотраслевой баланс': 'Цель обучения',
            'Результаты условного эксперимента': 'Исследовательский вопрос',
            'Концепция приложения для организации чтения': 'Потребность',
            'Тема без текста': 'Введение',
        }
        code = source[start:end] + '\nconsole.log(JSON.stringify(' + json.dumps(list(cases), ensure_ascii=False) + '.map(offlineOutlineSections)))'
        result = subprocess.run(['node', '-e', code], check=True, capture_output=True, encoding='utf-8')
        rows = json.loads(result.stdout)
        for (topic, expected), sections in zip(cases.items(), rows):
            with self.subTest(topic=topic):
                self.assertEqual(len(sections), 4)
                self.assertEqual(sections[0][0], expected)
                self.assertEqual(len({s[0] for s in sections}), 4)
                self.assertTrue(all(s[1] for s in sections))

    def test_no_model_outline_remains_explicitly_a_draft(self):
        source = (ROOT / 'app.js').read_text(encoding='utf-8')
        start = source.index('function extractiveDeck(')
        end = source.index('const sections=[]', start)
        branch = source[start:end]
        self.assertIn('offlineOutlineSections(topic)', branch)
        self.assertIn('Заготовка · без фактов', branch)
        self.assertIn('outlineOnly:true', branch)


if __name__ == '__main__':
    unittest.main()
