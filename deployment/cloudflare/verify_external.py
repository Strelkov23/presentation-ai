"""Verify external API access and rollback without making any inference calls."""
import json
import hashlib
from pathlib import Path
import os
import re
import urllib.error
import urllib.request
from verify_pilot import NoRedirect, USER_AGENT

EDITOR = 'https://strelkov23.github.io'
STATUS = '/api/public/status'

def verify_external(origin, editor_pilot=False, token='', public_daily_calls=0, opener=None, expected_revision=None, allow_stale_revision=False):
    if not re.fullmatch(r'https://presentation-ai-pilot\.[a-z0-9-]+\.workers\.dev',origin):
        raise ValueError('Invalid pilot origin.')
    if editor_pilot and not re.fullmatch(r'[A-Za-z0-9_-]{32,128}',token):
        raise ValueError('Invalid editor access configuration.')
    if type(public_daily_calls) is not int or not 0<=public_daily_calls<=20:
        raise ValueError('Invalid beta allowance.')
    if expected_revision is not None and not re.fullmatch(r'[a-f0-9]{64}',expected_revision):
        raise ValueError('Invalid expected Worker revision.')
    opener=opener or urllib.request.build_opener(NoRedirect())
    def check(label, method, headers, expected, cors=False, ready=None, path=STATUS):
        req=urllib.request.Request(origin+path,method=method,headers={'User-Agent':USER_AGENT,**headers})
        try:
            with opener.open(req,timeout=15) as result:
                status,head,raw=result.status,result.headers,result.read(4096)
        except urllib.error.HTTPError as error:
            with error:
                status,head,raw=error.code,error.headers,error.read(4096)
        if status!=expected:
            raise RuntimeError(f'{label}: HTTP {status}, expected {expected}.')
        if head.get('Access-Control-Allow-Origin')!=(EDITOR if cors else None):
            raise RuntimeError(f'{label}: unexpected CORS origin.')
        if head.get('Access-Control-Allow-Credentials') is not None:
            raise RuntimeError(f'{label}: unexpected credential permission.')
        if ready is not None and json.loads(raw)!=ready:
            raise RuntimeError(f'{label}: unexpected readiness response.')
        if ready is not None and expected_revision is not None:
            if head.get('X-Worker-Revision') != expected_revision:
                if not allow_stale_revision:
                    raise RuntimeError(f'{label}: deployed Worker revision is missing or outdated.')
                print(f'WARNING: {label}: deployed Worker revision is missing or outdated; readiness does not verify the current code.')
            else:
                print(f'PASS: {label}: deployed Worker revision matches current source.')
        if method=='OPTIONS' and cors and expected==204:
            if head.get('Access-Control-Allow-Methods')!=headers.get('Access-Control-Request-Method'):
                raise RuntimeError(f'{label}: wrong method permission.')
            allowed={v.strip().lower() for v in head.get('Access-Control-Allow-Headers','').split(',')}
            requested={v.strip().lower() for v in headers.get('Access-Control-Request-Headers','').split(',')}
            if not requested<=allowed:
                raise RuntimeError(f'{label}: missing request header permission.')
    active=editor_pilot or public_daily_calls>0
    check('Untrusted origin','GET',{'Origin':'https://untrusted.example'},401)
    check('Unauthenticated editor','GET',{'Origin':EDITOR},200 if public_daily_calls else 401,
          cors=active,ready={'ready':True,'limited':True} if public_daily_calls else None)
    check('Editor preflight','OPTIONS',{'Origin':EDITOR,'Access-Control-Request-Method':'GET',
          'Access-Control-Request-Headers':'authorization'},204 if active else 401,cors=active)
    check('Invalid bearer','GET',{'Origin':EDITOR,'Authorization':'Bearer invalid'},401,cors=active)
    # Status alone does not establish that a browser may send JSON to the
    # inference endpoints. OPTIONS verifies access without executing inference.
    for route in ('generate','chat','revise-text','revise-batch'):
        path='/api/public/'+route
        check('Preflight '+route,'OPTIONS',{'Origin':EDITOR,
              'Access-Control-Request-Method':'POST',
              'Access-Control-Request-Headers':'authorization,content-type' if editor_pilot else 'content-type'},
              204 if active else 401,cors=active,path=path)
    if active:
        check('Forbidden preflight header','OPTIONS',{'Origin':EDITOR,
              'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'x-unknown'},
              403,cors=True,path='/api/public/generate')
    if editor_pilot:
        check('Protected editor','GET',{'Origin':EDITOR,'Authorization':'Bearer '+token},200,
              cors=True,ready={'ready':True})
    return True

if __name__=='__main__':
    try:
        verify_external(os.environ.get('PILOT_ORIGIN',''),
                        os.environ.get('EDITOR_PILOT')=='true',
                        os.environ.get('EDITOR_API_TOKEN',''),
                        int(os.environ.get('PUBLIC_DAILY_CALLS','0')),
                        expected_revision=hashlib.sha256(Path(__file__).with_name('worker.mjs').read_bytes()).hexdigest() if os.environ.get('REQUIRE_CURRENT_WORKER')=='true' else None)
    except (ValueError,RuntimeError,urllib.error.URLError,TimeoutError) as error:
        # Never print a server-supplied response or a request with credentials.
        detail=str(error) if isinstance(error,RuntimeError) else type(error).__name__
        raise SystemExit('External access verification failed: '+detail) from None
    print('PASS: external access matches configured mode (no inference calls).')
