"""Detect accidental duplicated or syntactically invalid production modules."""
import ast
import collections
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class SourceIntegrityTest(unittest.TestCase):
    def test_python_modules_parse(self):
        paths = sorted(ROOT.glob('*.py')) + sorted((ROOT/'benchmarks').glob('*.py'))
        self.assertIn(ROOT/'pipeline.py', paths)
        self.assertIn(ROOT/'server.py', paths)
        for path in paths:
            with self.subTest(path=path.name):
                compile(path.read_text(encoding='utf-8'), str(path), 'exec')

    def test_no_duplicate_top_level_functions(self):
        paths = sorted(ROOT.glob('*.py')) + sorted((ROOT/'benchmarks').glob('*.py'))
        for path in paths:
            with self.subTest(path=path.name):
                tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
                counts = collections.Counter(
                    node.name for node in tree.body
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                )
                duplicates = [name for name, count in counts.items() if count > 1]
                self.assertEqual(duplicates, [], f'Duplicate definitions: {duplicates}')

    def test_pipeline_public_functions_present(self):
        tree = ast.parse((ROOT/'pipeline.py').read_text(encoding='utf-8'))
        names = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
        self.assertTrue({'run', 'audit', 'revision_safe', 'content_defects',
                         'outline_content_report', 'generation_schema', 'numeric_coverage',
                         'repetitive_slide_pairs', 'evidence'} <= names)

if __name__ == '__main__':
    unittest.main()
