"""Zero-inference post-deploy check. Never prints the password or request body."""
import base64
import json
import os
import re
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def verify(origin,password,opener=None):
    if not re.fullmatch(r'https://presentation-ai-pilot\.[a-z0-9-]+\.workers\.dev',origin):
        raise ValueError('Use the exact pilot workers.dev origin.')
    if not re.fullmatch(r'[!-~]{24,128}',password):
        raise ValueError('Pilot password is missing or invalid.')
    opener=opener or urllib.request.build_opener(NoRedirect())
    auth='Basic '+base64.b64encode(('pilot:'+password).encode('ascii')).decode('ascii')
    def get(path,authorized):
        headers={'Authorization':auth} if authorized else {}
        try:
            with opener.open(urllib.request.Request(origin+path,headers=headers),timeout=15) as response:
                return response.status,response.headers,response.read(200001)
        except urllib.error.HTTPError as error:
            with error:
                return error.code,error.headers,error.read(200001)
    for path in ('/','/about.html','/api/public/status','/hosted-config.js'):
        status,headers,_=get(path,False)
        if status!=401 or not headers.get('WWW-Authenticate','').startswith('Basic '):
            raise RuntimeError('Pilot access is not protected: '+path)
    status,headers,raw=get('/api/public/status',True)
    if status!=200 or json.loads(raw)!={'ready':True}:
        raise RuntimeError('Pilot configuration is not ready.')
    status,headers,raw=get('/hosted-config.js',True)
    if status!=200 or b'enabled:true' not in raw or 'noindex' not in headers.get('X-Robots-Tag',''):
        raise RuntimeError('Pilot frontend configuration is not ready.')
    # Check the protection of HTML and the public-facing asset itself.
    # This never invokes inference and sends no user material.
    for path in ('/','/about.html','/hosted-config.js'):
        status,headers,raw=get(path,True)
        if (status!=200 or 'noindex' not in headers.get('X-Robots-Tag','').lower()
                or 'no-store' not in headers.get('Cache-Control','').lower()
                or headers.get('X-Frame-Options','').upper()!='DENY'
                or headers.get('X-Content-Type-Options','').lower()!='nosniff'
                or headers.get('Referrer-Policy','').lower()!='no-referrer'):
            raise RuntimeError('Pilot asset protection is incomplete: '+path)
        if path in ('/','/about.html') and b'name="robots" content="noindex, nofollow"' not in raw:
            raise RuntimeError('Pilot HTML indexing policy is incorrect: '+path)
    return True

if __name__=='__main__':
    origin=os.environ.get('PILOT_ORIGIN','')
    password=os.environ.get('PILOT_PASSWORD','')
    for attempt in range(5):
        try:
            verify(origin,password)
            print('PASS: protected site, configured API and enabled frontend (no inference calls).')
            break
        except (RuntimeError,urllib.error.URLError,TimeoutError,json.JSONDecodeError):
            if attempt==4:
                raise SystemExit('Pilot verification failed; check deployment and access settings.')
            time.sleep(5)
