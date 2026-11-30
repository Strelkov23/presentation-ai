"""Verify activation is opt-in and fail-closed; rollback needs no network."""
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deployment'/'cloudflare'))
from prepare_public_config import prepare

ORIGIN='https://presentation-ai-pilot.example.workers.dev'
class ConfigTests(unittest.TestCase):
    def test_public_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            verify=Mock(return_value=True)
            out=Path(tmp)/'public'/'hosted-config.js'
            self.assertEqual(prepare(ORIGIN,3,out,verifier=verify),out)
            verify.assert_called_once_with(ORIGIN,False,'',3)
            self.assertEqual(out.read_text(encoding='utf-8'),
                'window.PRESENTATION_HOSTED_CONFIG=Object.freeze({enabled:true,apiOrigin:"'+ORIGIN+'"});\n')
            with self.assertRaises(FileExistsError):
                prepare(ORIGIN,3,out,verifier=verify)
    def test_unavailable_never_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'public'/'hosted-config.js'
            for verifier in (Mock(return_value=False),Mock(side_effect=RuntimeError('offline'))):
                with self.assertRaises(RuntimeError):
                    prepare(ORIGIN,3,out,verifier=verifier)
                self.assertFalse(out.exists())
                self.assertFalse(out.parent.exists())
    def test_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'hosted-config.js'
            verify=Mock(return_value=True)
            for origin,n in [(ORIGIN,0),(ORIGIN,21),(ORIGIN,True),(ORIGIN+'/',3),('https://other.example',3),('',3)]:
                with self.assertRaises(ValueError):
                    prepare(origin,n,out,verifier=verify)
            with self.assertRaises(ValueError):
                prepare(ORIGIN,3,out.with_name('index.html'),verifier=verify)
            self.assertFalse(out.exists())
            verify.assert_not_called()
    def test_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'rollback'/'hosted-config.js'
            verify=Mock(side_effect=AssertionError('network not allowed'))
            prepare('',0,out,True,verify)
            self.assertEqual(out.read_text(encoding='utf-8'),
                'window.PRESENTATION_HOSTED_CONFIG=Object.freeze({enabled:false});\n')
            for origin,n in [(ORIGIN,0),('',3)]:
                with self.assertRaises(ValueError):
                    prepare(origin,n,out,True,verify)
            verify.assert_not_called()

if __name__=='__main__':
    unittest.main()
