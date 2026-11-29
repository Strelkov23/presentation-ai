"""Zero-inference smoke verifier rejects exposed assets, bad origins and redirects."""
import io,sys,unittest,urllib.error
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deployment'/'cloudflare'))
from verify_pilot import verify
ORIGIN='https://presentation-ai-pilot.example.workers.dev'
PASSWORD='private-test-password-123456789'
class Response(io.BytesIO):
    def __init__(self,status,headers,data):
        super().__init__(data)
        self.status=status
        self.headers=headers
class Opener:
    def __init__(self,exposed=False,redirect=False):
        self.exposed=exposed;self.redirect=redirect;self.calls=[]
    def open(self,req,timeout):
        self.calls.append(req)
        assert req.get_method()=='GET'
        assert timeout==15
        if not req.has_header('Authorization'):
            return Response(200 if self.exposed else 401,{'WWW-Authenticate':'Basic realm="pilot"'},b'')
        if self.redirect:
            raise urllib.error.HTTPError(req.full_url,302,'redirect',{},io.BytesIO(b''))
        if req.full_url.endswith('/status'):
            return Response(200,{},b'{"ready":true}')
        return Response(200,{'X-Robots-Tag':'noindex'},b'enabled:true')
class Tests(unittest.TestCase):
    def test_pass(self):
        opener=Opener()
        self.assertTrue(verify(ORIGIN,PASSWORD,opener))
        self.assertEqual(len(opener.calls),5)
        self.assertFalse(any('generate' in r.full_url or 'chat' in r.full_url for r in opener.calls))
    def test_exposed(self):
        with self.assertRaises(RuntimeError):verify(ORIGIN,PASSWORD,Opener(exposed=True))
    def test_redirect(self):
        with self.assertRaises(RuntimeError):verify(ORIGIN,PASSWORD,Opener(redirect=True))
    def test_bad_origin(self):
        with self.assertRaises(ValueError):verify('https://other.example',PASSWORD,Opener())
if __name__=='__main__':unittest.main()
