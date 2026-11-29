"""Zero-inference post-deploy check. Never prints the password or request body."""
import base64
import json
import os
import re
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

USER_AGENT='PresentationAI-PilotCheck/1.0 (+https://github.com/Strelkov23/presentation-ai)'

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
        headers={'User-Agent':USER_AGENT}
        if authorized:headers['Authorization']=auth
        try:
            with opener.open(urllib.request.Request(origin+path,headers=headers),timeout=15) as response:
                return response.status,response.headers,response.read(200001)
        except urllib.error.HTTPError as error:
            with error:
                return error.code,error.headers,error.read(200001)
    for path in ('/','/about','/about.html','/api/public/status','/hosted-config.js'):
        status,headers,_=get(path,False)
        if status!=401 or not headers.get('WWW-Authenticate','').startswith('Basic '):
            raise RuntimeError(f'Unauthenticated {path}: HTTP {status}, expected Basic 401.')
    status,headers,raw=get('/api/public/status',True)
    if status!=200:
        raise RuntimeError(f'Authenticated API status: HTTP {status}, expected 200.')
    if json.loads(raw)!={'ready':True}:
        raise RuntimeError('Authenticated API did not report readiness.')
    # Cloudflare's default HTML handling serves about.html at /about
    # and redirects /about.html. Verify the canonical URL directly, without
    # following redirects or forwarding credentials to a different origin.
    for path in ('/','/about','/hosted-config.js'):
        status,headers,raw=get(path,True)
        if status!=200:
            raise RuntimeError(f'Authenticated {path}: HTTP {status}, expected 200.')
        checks={
            'X-Robots-Tag':'noindex' in headers.get('X-Robots-Tag','').lower(),
            'Cache-Control':'no-store' in headers.get('Cache-Control','').lower(),
            'X-Frame-Options':headers.get('X-Frame-Options','').upper()=='DENY',
            'X-Content-Type-Options':headers.get('X-Content-Type-Options','').lower()=='nosniff',
            'Referrer-Policy':headers.get('Referrer-Policy','').lower()=='no-referrer',
        }
        missing=[name for name,ok in checks.items() if not ok]
        if missing:
            raise RuntimeError('Pilot asset protection is incomplete: '+path+'; '+', '.join(missing))
        if path in ('/','/about') and b'name="robots" content="noindex, nofollow"' not in raw:
            raise RuntimeError('Pilot HTML indexing policy is incorrect: '+path)
        if path=='/hosted-config.js' and b'enabled:true' not in raw:
            raise RuntimeError('Pilot frontend configuration is not ready.')
    return True

if __name__=='__main__':
    origin=os.environ.get('PILOT_ORIGIN','')
    password=os.environ.get('PILOT_PASSWORD','')
    for attempt in range(5):
        try:
            verify(origin,password)
            print('PASS: protected site, configured API and enabled frontend (no inference calls).')
            break
        except (RuntimeError,urllib.error.URLError,TimeoutError,json.JSONDecodeError) as error:
            # Only our fixed path/status/header diagnostics are printed.
            detail=str(error) if isinstance(error,RuntimeError) else type(error).__name__
            print(f'Attempt {attempt+1}/5: {detail}',flush=True)
            if attempt==4:
                raise SystemExit('Pilot verification failed: '+detail) from None
            time.sleep(5)
