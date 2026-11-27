import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'benchmarks'))
from check import check

class BenchmarkTests(unittest.TestCase):
    case = {'count': 1, 'required': ['120', 'условн'], 'forbidden': ['подтверждает']}
    def test_pass(self):
        r = check(self.case, {'slides': [{'heading':'УСЛОВНЫЕ данные', 'body':'120'}]})
        self.assertTrue(r['count_ok']); self.assertFalse(r['missing_fragments']); self.assertFalse(r['forbidden_fragments'])
    def test_failures(self):
        r = check(self.case, {'slides':[{'heading':'','body':'подтверждает'}]})
        self.assertEqual(r['empty_headings'], [1]); self.assertEqual(len(r['missing_fragments']), 2); self.assertEqual(r['forbidden_fragments'], ['подтверждает'])
    def test_freeform(self):
        r = check(self.case, {'slides':[{'layout':'free','heading':'Условные', 'elements':[{'kind':'text','text':'Условные данные 120'}]}]})
        self.assertFalse(r['missing_fragments'])
    def test_hidden_metadata_and_notes(self):
        r=check(self.case,{'slides':[{'layout':'free','heading':'Условные','body':'120','notes':'120 подтверждает','elements':[{'kind':'text','text':'Условные'},{'kind':'text','text':'120','hidden':True},{'kind':'text','text':'120','opacity':0}]}]})
        self.assertEqual(r['missing_fragments'],['120'])
        self.assertEqual(r['notes_only_fragments'],['120'])
        self.assertEqual(r['forbidden_in_notes'],['подтверждает'])
    def test_truncated_body(self):
        r=check(self.case,{'slides':[{'layout':'body','heading':'Условные','body':'\n'.join(['тезис']*8+['120'])}]})
        self.assertEqual(r['missing_fragments'],['120'])
    def test_number_boundaries(self):
        for value in ('1200','1120','120,5','0.120'):
            r=check(self.case,{'slides':[{'heading':'Условные','body':value}]})
            self.assertEqual(r['missing_fragments'],['120'])
        self.assertFalse(check(self.case,{'slides':[{'heading':'Условные','body':'120.'}]})['missing_fragments'])
    def test_count(self):
        self.assertFalse(check(self.case, {'slides': []})['count_ok'])
    def test_invalid(self):
        with self.assertRaises(ValueError): check(self.case, {'slides':[1]})

if __name__ == '__main__': unittest.main()
