"""Acceptance gate rejects missing, failed, duplicate and skipped tests."""
import unittest
from release_gate import assess
WORKFLOW='run: |\n    python tests/run_all.py \\\n      --pattern test_a.py \\\n      --pattern test_b.py\n'
def row(name,**changes):
    return dict(file=name,status='pass',returncode=0,kind='script',**changes)
class ReleaseGateTests(unittest.TestCase):
    def test_complete(self):
        r=assess(WORKFLOW,[[row('test_a.py')],[row('test_b.py')]])
        self.assertEqual(r['editor_acceptance'],'pass')
        self.assertEqual(r['expected_files'],2)
        self.assertFalse(r['public_release_certified'])
    def test_missing_and_invalid(self):
        for reports in ([],[None],[[row('test_a.py')]],[[row('test_a.py'),{}]]):
            self.assertEqual(assess(WORKFLOW,reports)['editor_acceptance'],'blocked')
    def test_failed_duplicate_unknown(self):
        a,b=row('test_a.py'),row('test_b.py')
        for bad in (dict(b,status='fail',returncode=1),dict(b,status='timeout',returncode=None),
                    dict(b,file='test_c.py'),dict(b,kind='unknown'),dict(b,returncode=False),
                    dict(b,kind='pytest',tests=2,skipped=2),dict(b,kind='unittest',tests=None,skipped=None)):
            self.assertEqual(assess(WORKFLOW,[[a,bad]])['editor_acceptance'],'blocked')
        self.assertEqual(assess(WORKFLOW,[[a,b],[a]])['editor_acceptance'],'blocked')
    def test_non_skipped(self):
        a=row('test_a.py')
        b=dict(row('test_b.py'),kind='pytest',tests=2,skipped=1)
        self.assertEqual(assess(WORKFLOW,[[a,b]])['editor_acceptance'],'pass')
if __name__=='__main__':
    unittest.main()
