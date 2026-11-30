"""Verify the deployment access check against simulated response modes."""
import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path
from email.message import Message

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deployment'/'cloudflare'))
from verify_external import verify_external, EDITOR, STATUS

ORIGIN='https://presentation-ai-pilot.example.workers.dev'
TOKEN='test-only-token-012345678901234567890'

class FakeResponse(io.BytesIO):
    def __init__(self,status,headers,data):
        super().__init__(json.dumps(data).encode())
        self.status=status
        self.headers=headers

class FakeOpener:
    def __init__(self,protected=False,beta=False):
        self.protected,self.beta=protected,beta
        self.calls=[]
    def open(self,req,timeout):
        assert req.full_url==ORIGIN+STATUS
        assert req.method in ('GET','OPTIONS')
        assert req.data is None
        self.calls.append(req.method)
        headers=Message()
        origin=req.get_header('Origin')
        auth=req.get_header('Authorization')
        active=origin==EDITOR and (self.protected or self.beta)
        status,data=401,{'error':'denied'}
        if active:
            headers['Access-Control-Allow-Origin']=EDITOR
            if req.method=='OPTIONS':
                status=204
                headers['Access-Control-Allow-Methods']='GET'
                headers['Access-Control-Allow-Headers']='Authorization, Content-Type'
            elif self.protected and auth=='Bearer '+TOKEN:
                status,data=200,{'ready':True}
            elif not auth and self.beta:
                status,data=200,{'ready':True,'limited':True}
        if status>=400:
            raise urllib.error.HTTPError(req.full_url,status,'denied',headers,io.BytesIO(json.dumps(data).encode()))
        return FakeResponse(status,headers,data)

class ExternalVerificationTest(unittest.TestCase):
    def test_all_modes(self):
        for protected,beta in ((False,False),(True,False),(False,True),(True,True)):
            with self.subTest(protected=protected,beta=beta):
                opener=FakeOpener(protected,beta)
                self.assertTrue(verify_external(ORIGIN,protected,TOKEN,3 if beta else 0,opener))
                self.assertEqual(len(opener.calls),5 if protected else 4)
    def test_rollback_detects_stale_access(self):
        with self.assertRaises(RuntimeError):
            verify_external(ORIGIN,False,'',0,FakeOpener(True,False))
        with self.assertRaises(RuntimeError):
            verify_external(ORIGIN,False,'',0,FakeOpener(False,True))
    def test_fail_closed_configuration(self):
        with self.assertRaises(ValueError):
            verify_external(ORIGIN,True,'short',0,FakeOpener())
        with self.assertRaises(ValueError):
            verify_external(ORIGIN,False,'',21,FakeOpener())

if __name__=='__main__':
    unittest.main()
