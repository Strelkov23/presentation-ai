import sys,unittest,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'benchmarks'))
from run_browser import evaluate_status
class BenchmarkGates(unittest.TestCase):
    def setUp(self):
        self.c=dict(count_ok=True,empty_headings=[],missing_fragments=[],forbidden_fragments=[],forbidden_in_notes=[])
    def test_strict_layout(self):
        self.assertEqual(evaluate_status(self.c,{'flagged':1},[],[]),dict(content_pass=True,layout_pass=False,export_pass=None,generation_pass=None,status='fail'))
        self.assertEqual(evaluate_status(self.c,{'flagged':0},[],[])['status'],'pass')
    def test_content_and_infrastructure(self):
        self.assertEqual(evaluate_status(self.c,{'flagged':0},['error'],[])['status'],'fail')
        self.assertEqual(evaluate_status(self.c,{'flagged':0},[],['external'])['status'],'fail')
        self.c['missing_fragments']=['64']
        self.assertFalse(evaluate_status(self.c,{'flagged':0},[],[])['content_pass'])
    def test_suites(self):
        cases=[c for name in ('cases.json','universal_cases.json') for c in json.loads((ROOT/'benchmarks'/name).read_text(encoding='utf-8'))]
        self.assertEqual(len({c['id'] for c in cases}),len(cases))
        self.assertGreaterEqual(len(cases),12)
        self.assertTrue(all(isinstance(c['id'],str) and c['id'].strip() for c in cases))
if __name__=='__main__':unittest.main()
