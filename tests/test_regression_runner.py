"""Exercise the complete regression runner on real temporary test suites."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

RUNNER=Path(__file__).with_name('run_all.py')

class RegressionRunnerTest(unittest.TestCase):
    def run_suite(self, fixtures, timeout=30):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            tests=root/'tests'; tests.mkdir()
            shutil.copyfile(RUNNER,tests/'run_all.py')
            for name,source in fixtures.items():
                (tests/name).write_text(source,encoding='utf-8')
            output=root/'results'
            run=subprocess.run([sys.executable,str(tests/'run_all.py'),'--timeout',str(timeout),'--output',str(output)],
                               cwd=root,capture_output=True,text=True,timeout=120)
            rows={r['file']:r for r in json.loads((output/'summary.json').read_text(encoding='utf-8'))}
            logs={name:(output/(Path(name).stem+'.log')).read_text(encoding='utf-8') for name in fixtures}
            return run,rows,logs

    def test_all_runner_types(self):
        fixtures={
            'test_unit.py':'import unittest\nclass TestCase(unittest.TestCase):\n def test_ok(self): self.assertEqual(2+2,4)\n',
            'test_function.py':'def test_ok():\n assert 2+2==4\n',
            'test_class.py':'class TestExample:\n def test_ok(self): assert True\n',
            'test_script.py':'assert 2+2==4\nprint("script executed")\n',
        }
        run,rows,logs=self.run_suite(fixtures)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        self.assertEqual(len(rows),4)
        for name,kind,total in [('test_unit.py','unittest',1),('test_function.py','pytest',1),('test_class.py','pytest',1),('test_script.py','script',None)]:
            self.assertEqual(rows[name]['kind'],kind)
            self.assertEqual(rows[name]['tests'],total)
            self.assertEqual(rows[name]['status'],'pass')
        self.assertIn('script executed',logs['test_script.py'])

    def test_no_false_success(self):
        fixtures={
            'test_empty.py':'import unittest\nclass Example(unittest.TestCase): pass\n',
            'test_skipped_unit.py':'import unittest\n@unittest.skip("fixture")\nclass Example(unittest.TestCase):\n def test_ok(self): pass\n',
            'test_skipped_pytest.py':'import pytest\n@pytest.mark.skip(reason="fixture")\ndef test_ok(): pass\n',
            'test_failure.py':'def test_bad(): assert False\n',
            'test_z_script.py':'print("ran after failures")\n',
        }
        run,rows,logs=self.run_suite(fixtures)
        self.assertEqual(run.returncode,1,run.stdout+run.stderr)
        self.assertEqual(rows['test_empty.py']['tests'],0)
        self.assertEqual(rows['test_empty.py']['status'],'fail')
        for name in ['test_skipped_unit.py','test_skipped_pytest.py']:
            self.assertEqual(rows[name]['status'],'fail')
            self.assertEqual(rows[name]['skipped'],1)
            self.assertIn('no non-skipped',logs[name])
        self.assertEqual(rows['test_failure.py']['status'],'fail')
        self.assertEqual(rows['test_z_script.py']['status'],'pass')
        self.assertIn('ran after failures',logs['test_z_script.py'])

    def test_timeout_and_syntax_error(self):
        run,rows,logs=self.run_suite({'test_timeout.py':'import time\ntime.sleep(10)\n','test_syntax.py':'def broken(\n','test_z_script.py':'assert True\n'},timeout=1)
        self.assertEqual(run.returncode,1)
        self.assertEqual(rows['test_timeout.py']['status'],'timeout')
        self.assertEqual(rows['test_syntax.py']['status'],'fail')
        self.assertEqual(rows['test_z_script.py']['status'],'pass')

    def test_multiple_patterns_are_deduplicated_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            tests=root/'tests'; tests.mkdir()
            shutil.copyfile(RUNNER,tests/'run_all.py')
            for name in ('test_a.py','test_ab.py','test_b.py'):
                (tests/name).write_text('assert True\n',encoding='utf-8')
            output=root/'results'
            command=[sys.executable,str(tests/'run_all.py'),'--output',str(output)]
            run=subprocess.run(command+['--pattern','test_a*.py','--pattern','test_ab.py'],
                               capture_output=True,text=True,timeout=30)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            rows=json.loads((output/'summary.json').read_text(encoding='utf-8'))
            self.assertEqual([r['file'] for r in rows],['test_a.py','test_ab.py'])
            self.assertTrue(all(r['status']=='pass' for r in rows))
            run=subprocess.run(command+['--pattern','test_a.py','--pattern','missing.py'],
                               capture_output=True,text=True,timeout=30)
            self.assertEqual(run.returncode,2)
            self.assertIn('no tests matched: missing.py',run.stderr)

if __name__=='__main__':unittest.main()
