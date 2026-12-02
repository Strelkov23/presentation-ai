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
    def __init__(self,exposed=False,redirect=False,missing_header=None,wrong_robots=False):
        self.exposed=exposed;self.redirect=redirect;self.calls=[];self.missing_header=missing_header;self.wrong_robots=wrong_robots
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
        headers={'X-Robots-Tag':'noindex','Cache-Control':'no-store','X-Frame-Options':'DENY','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'}
        if self.missing_header:headers.pop(self.missing_header,None)
        data=b'enabled:true' if req.full_url.endswith('/hosted-config.js') else b'<meta name="robots" content="noindex, nofollow">'
        if self.wrong_robots and not req.full_url.endswith('/hosted-config.js'):data=b'<meta name="robots" content="index">'
        return Response(200,headers,data)
class Tests(unittest.TestCase):
    def test_pass(self):
        opener=Opener()
        self.assertTrue(verify(ORIGIN,PASSWORD,opener))
        self.assertEqual(len(opener.calls),9)
        self.assertEqual(sum(r.has_header('Authorization') for r in opener.calls),4)
        self.assertFalse(any('generate' in r.full_url or 'chat' in r.full_url for r in opener.calls))
    def test_exposed(self):
        with self.assertRaises(RuntimeError):verify(ORIGIN,PASSWORD,Opener(exposed=True))
    def test_redirect(self):
        with self.assertRaises(RuntimeError):verify(ORIGIN,PASSWORD,Opener(redirect=True))
    def test_asset_headers(self):
        for header in ('Cache-Control','X-Frame-Options','X-Content-Type-Options','Referrer-Policy','X-Robots-Tag'):
            with self.subTest(header=header),self.assertRaises(RuntimeError):verify(ORIGIN,PASSWORD,Opener(missing_header=header))
    def test_robots(self):
        with self.assertRaises(RuntimeError):verify(ORIGIN,PASSWORD,Opener(wrong_robots=True))
    def test_bad_origin(self):
        with self.assertRaises(ValueError):verify('https://other.example',PASSWORD,Opener())
if __name__=='__main__':unittest.main()
