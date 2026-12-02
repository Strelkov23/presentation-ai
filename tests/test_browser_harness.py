from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import browser_harness as h

class BrowserHarnessTest(unittest.TestCase):
    def test_inlines_in_document_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'index.html').write_text('<script src="first.js"></script><script src="second.js"></script>', encoding='utf-8')
            (root/'first.js').write_text('const a=1;', encoding='utf-8')
            (root/'second.js').write_text('const b="</script>";', encoding='utf-8')
            with patch.object(h, 'ROOT', root):
                result = h.editor_html({'first.js':lambda s:s.replace('1','2')})
                self.assertIn('const a=2;', result)
                self.assertIn(r'<\/script>', result)
                self.assertLess(result.index('const a'),result.index('const b'))
                self.assertNotIn('src=', result)
                with self.assertRaises(ValueError):
                    h.editor_html({'missing.js':lambda s:s})
    def test_hosted_default_and_explicit_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'index.html').write_text('<script src="hosted-config.js"></script>',encoding='utf-8')
            (root/'hosted-config.js').write_text('enabled:true',encoding='utf-8')
            with patch.object(h,'ROOT',root):
                self.assertIn('enabled:false',h.editor_html())
                self.assertIn('enabled:true',h.editor_html({'hosted-config.js':lambda s:s}))
    def test_invalid_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(h,'ROOT',root):
                for html in ('<script src="missing.js"></script>','<script src="../escape.js"></script>','<script src="a.js"></script><script src="a.js"></script>'):
                    (root/'index.html').write_text(html,encoding='utf-8')
                    with self.assertRaises(ValueError):
                        h.editor_html()

if __name__ == '__main__':
    unittest.main()
