"""Detect accidental duplicated or syntactically invalid production modules."""
import ast
import json
import subprocess
import tempfile
from html.parser import HTMLParser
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

    def test_inline_and_worker_javascript_parse(self):
        class Scripts(HTMLParser):
            def __init__(self):
                super().__init__()
                self.current = None
                self.scripts = []

            def handle_starttag(self, tag, attrs):
                if tag == 'script' and 'src' not in dict(attrs):
                    self.current = (dict(attrs).get('type', ''), [])

            def handle_data(self, data):
                if self.current is not None:
                    self.current[1].append(data)

            def handle_endtag(self, tag):
                if tag == 'script' and self.current is not None:
                    self.scripts.append((self.current[0], ''.join(self.current[1])))
                    self.current = None

        parser = Scripts()
        parser.feed((ROOT/'index.html').read_text(encoding='utf-8'))
        self.assertTrue(parser.scripts)
        with tempfile.TemporaryDirectory() as tmp:
            for i, (kind, source) in enumerate(parser.scripts):
                with self.subTest(script=i):
                    if kind == 'application/ld+json':
                        json.loads(source)
                    elif kind in ('', 'text/javascript', 'application/javascript', 'module'):
                        file = Path(tmp)/('inline-'+str(i)+('.mjs' if kind == 'module' else '.js'))
                        file.write_text(source, encoding='utf-8')
                        result = subprocess.run(['node', '--check', str(file)], capture_output=True, text=True)
                        self.assertEqual(result.returncode, 0, result.stderr)
            worker = ROOT/'deployment'/'cloudflare'/'worker.mjs'
            result = subprocess.run(['node', '--check', str(worker)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_pipeline_public_functions_present(self):
        tree = ast.parse((ROOT/'pipeline.py').read_text(encoding='utf-8'))
        names = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
        self.assertTrue({'run', 'audit', 'revision_safe', 'content_defects',
                         'outline_content_report', 'generation_schema', 'numeric_coverage',
                         'repetitive_slide_pairs', 'evidence'} <= names)

if __name__ == '__main__':
    unittest.main()
