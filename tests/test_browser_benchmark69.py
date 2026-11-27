"""Smoke-test browser benchmark with the offline extractor and no model weights."""
import json, sys, tempfile, threading, unittest
from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'benchmarks')]
import server
from run_browser import render_run

class BrowserBenchmark(unittest.TestCase):
    def test_artifacts(self):
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
        t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
        case=dict(id='smoke',topic='Экономический доклад',count=5,
                  material='Выпуск составил 120 единиц. Спрос составил 90 единиц.',
                  required=['120','90'],forbidden=['999'])
        try:
            with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
                try:
                    output=Path(d)/'run'
                    r=render_run(browser,case,output,port=http.server_port)
                    self.assertIn(r['status'],['pass','fail'],r)
                    deck=json.loads((output/'project.json').read_text())
                    self.assertEqual(len(list(output.glob('slide-*.png'))),len(deck['slides']))
                    self.assertEqual(len(Presentation(output/'presentation.pptx').slides),len(deck['slides']))
                    self.assertFalse(r['browser_errors'],r)
                    self.assertFalse(r['blocked_browser_requests'],r)
                    self.assertFalse(r['content_check']['missing_fragments'],r)
                    layout=json.loads((output/'layout-check.json').read_text())
                    self.assertEqual(layout['total'],len(deck['slides']))
                    self.assertEqual(layout['flagged'],sum(bool(s['warnings']) for s in layout['slides']))
                finally:
                    browser.close()
        finally:
            http.shutdown();http.server_close();t.join()

if __name__=='__main__':unittest.main()
