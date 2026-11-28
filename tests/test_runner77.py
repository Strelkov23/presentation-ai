import tempfile,unittest,sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_all import test_command
class RunnerTests(unittest.TestCase):
    def test_unittest_without_main(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test_fixture.py'
            p.write_text('import unittest\nclass Sample(unittest.TestCase):\n    def test_failure(self): self.fail("executed")\n')
            cmd,kind=test_command(p)
            self.assertEqual(kind,'unittest')
            r=subprocess.run(cmd,capture_output=True)
            self.assertNotEqual(r.returncode,0)
            self.assertIn(b'executed',r.stderr)
    def test_script(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test_fixture.py'
            p.write_text('assert True\n')
            cmd,kind=test_command(p)
            self.assertEqual(kind,'script')
            self.assertEqual(cmd,[sys.executable,str(p)])
if __name__=='__main__':unittest.main()
