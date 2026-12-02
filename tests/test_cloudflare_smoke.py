"""Smoke-test driver with an in-memory HTTPS response fixture, no real calls."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'deployment'/'cloudflare'))
import smoke_pilot as m

ORIGIN='https://presentation-ai-pilot.example.workers.dev'
PASSWORD='synthetic-private-password-12345'

class Response:
    status=200
    def __init__(self,data):
        self.data=json.dumps(data).encode('utf-8')
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def read(self,n):return self.data[:n]

class PublicResponse(Response):
    headers={'Access-Control-Allow-Origin':m.EDITOR}

class PublicFixture:
    def __init__(self,data):
        self.data=data
        self.calls=[]
    def open(self,request,timeout):
        self.calls.append(request)
        assert request.get_method()=='POST'
        assert request.get_header('Origin')==m.EDITOR
        assert request.get_header('Authorization') is None
        assert request.full_url==ORIGIN+'/api/public/generate'
        assert timeout==240
        return PublicResponse(self.data)

class Fixture:
    def __init__(self,responses):
        self.responses=list(responses)
        self.calls=[]
    def open(self,request,timeout):
        self.calls.append(request.full_url.rsplit('/',1)[-1])
        assert request.get_method()=='POST'
        assert request.get_header('Origin')==ORIGIN
        assert request.get_header('Authorization').startswith('Basic ')
        assert timeout==240
        return Response(self.responses.pop(0))

class SmokeTest(unittest.TestCase):
    def responses(self):
        return [
            {'slides':[{'heading':'Слайд '+str(i),'body':'Тезис '+str(i) if i else ''} for i in range(5)]},
            {'answer':'Каталог помогает искать книги.'},
            {'text':'Произведено 120 тонн.'},
            {'revisions':[{'id':1,'text':'120 тонн выпущено.'},{'id':2,'text':'Израсходовано 45 кг.'}]}
        ]
    def test_complete(self):
        fixture=Fixture(self.responses())
        with patch.object(m,'verify',return_value=True) as verify:
            result=m.smoke(ORIGIN,PASSWORD,fixture)
        verify.assert_called_once_with(ORIGIN,PASSWORD,fixture)
        self.assertEqual(fixture.calls,['generate','chat','revise-text','revise-batch'])
        self.assertEqual(len(result),4)
        self.assertTrue(all(r['pass'] and r['seconds']>=0 for r in result))
        self.assertTrue(all(set(r)=={'route','seconds','pass'} for r in result))
    def test_invalid_result_stops_without_retry(self):
        responses=self.responses()
        responses[2]={'text':'Произведено 999 тонн.'}
        fixture=Fixture(responses)
        with patch.object(m,'verify',return_value=True):
            with self.assertRaisesRegex(RuntimeError,'revise-text: invalid result'):
                m.smoke(ORIGIN,PASSWORD,fixture)
        self.assertEqual(fixture.calls,['generate','chat','revise-text'])
    def test_public_title_only(self):
        fixture=PublicFixture(self.responses()[0])
        with patch.object(m,'verify_external',return_value=True) as verify:
            result=m.smoke_public(ORIGIN,5,fixture)
        verify.assert_called_once_with(ORIGIN,public_daily_calls=5,opener=fixture)
        self.assertEqual(len(fixture.calls),1)
        self.assertEqual(set(json.loads(fixture.calls[0].data)),{'topic','count','genre'})
        self.assertEqual(result[0]['route'],'public-generate')
    def test_public_disabled_or_unreachable_never_calls_model(self):
        fixture=PublicFixture({})
        for limit in (0,-1,21,True):
            with self.assertRaises(ValueError):m.smoke_public(ORIGIN,limit,fixture)
        with patch.object(m,'verify_external',side_effect=RuntimeError('Unavailable')):
            with self.assertRaises(RuntimeError):m.smoke_public(ORIGIN,5,fixture)
        self.assertEqual(fixture.calls,[])
    def test_public_invalid_deck_no_retry(self):
        fixture=PublicFixture({'slides':[]})
        with patch.object(m,'verify_external',return_value=True):
            with self.assertRaisesRegex(RuntimeError,'invalid deck'):
                m.smoke_public(ORIGIN,5,fixture)
        self.assertEqual(len(fixture.calls),1)
    def test_unprotected_site_never_calls_model(self):
        fixture=Fixture([])
        with patch.object(m,'verify',side_effect=RuntimeError('Pilot access is not protected')):
            with self.assertRaises(RuntimeError):
                m.smoke(ORIGIN,PASSWORD,fixture)
        self.assertEqual(fixture.calls,[])

if __name__=='__main__':unittest.main()
