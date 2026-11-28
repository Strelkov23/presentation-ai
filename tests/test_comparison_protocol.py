"""Synthetic records test the reporting mechanism, not actual competitor quality."""
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'benchmarks'))
import compare

class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.suite=[{'id':str(i),'topic':'Topic','task':'Task','count':5,'required':['PRIVATE']} for i in range(10)]
        self.tasks,self.runs,self.ratings=compare.prepare(self.suite,seed=1)

    def fill_run(self,run):
        run.update(status='available',version_or_tier='TEST',environment='TEST',evidence='synthetic fixture',
                   seconds='10',manual_edits='2',fact_errors='1',invented_sources='0',pptx_opened='yes')
        for r in self.ratings:
            if r['blind_id']==run['blind_id']:
                r.update({d:'4' for d in compare.DIMENSIONS})

    def test_manifest(self):
        self.assertEqual(len(self.runs),120)
        self.assertEqual(len(self.ratings),360)
        self.assertEqual(len({r['blind_id'] for r in self.runs}),120)
        self.assertNotIn('required',self.tasks[0])
        self.assertNotIn('product',self.ratings[0])
        self.assertEqual(compare.prepare(self.suite,seed=1)[1],self.runs)

    def test_empty(self):
        r=compare.summarize(self.suite,self.runs,self.ratings)
        self.assertFalse(r['complete']);self.assertEqual(r['fully_audited'],0)
        self.assertTrue(all(x['means'] is None for x in r['products'].values()))

    def test_partial(self):
        self.fill_run(self.runs[0]);r=compare.summarize(self.suite,self.runs,self.ratings)
        self.assertFalse(r['complete']);self.assertEqual(r['fully_audited'],1)
        self.assertEqual(r['products'][self.runs[0]['product']]['means']['content'],4)
        self.runs[0]['pptx_opened']='not_tested'
        self.assertEqual(compare.summarize(self.suite,self.runs,self.ratings)['fully_audited'],0)

    def test_full_fixture(self):
        for run in self.runs:self.fill_run(run)
        r=compare.summarize(self.suite,self.runs,self.ratings)
        self.assertTrue(r['complete']);self.assertEqual(r['fully_audited'],120)
        self.assertTrue(all(x['fact_errors']==30 and x['pptx_opened']==30 for x in r['products'].values()))

    def test_missing_and_duplicate(self):
        with self.assertRaises(ValueError):compare.summarize(self.suite,self.runs[:-1],self.ratings)
        with self.assertRaises(ValueError):compare.summarize(self.suite,self.runs,self.ratings+[self.ratings[0]])
        self.runs[0]['status']='unavailable'
        with self.assertRaises(ValueError):compare.summarize(self.suite,self.runs,self.ratings)
        self.runs[0]['status_reason']='No access'
        self.assertFalse(compare.summarize(self.suite,self.runs,self.ratings)['complete'])
        self.ratings[0].update({d:'3' for d in compare.DIMENSIONS})
        with self.assertRaises(ValueError):compare.summarize(self.suite,self.runs,self.ratings)

    def test_invalid_rating(self):
        self.fill_run(self.runs[0]);self.ratings[0]['content']='6'
        with self.assertRaises(ValueError):compare.summarize(self.suite,self.runs,self.ratings)
        self.ratings[0]['content']='';self.ratings[0]['composition']='4'
        with self.assertRaises(ValueError):compare.summarize(self.suite,self.runs,self.ratings)

    def test_csv_and_invalid_design(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'ratings.csv';compare.write_csv(p,compare.RATING_FIELDS,self.ratings)
            self.assertEqual(len(compare.read_csv(p)),360)
        with self.assertRaises(ValueError):compare.prepare(self.suite,0)
        with self.assertRaises(ValueError):compare.summarize(self.suite,[],[],0)

if __name__=='__main__':unittest.main()
