"""Opt-in real inference smoke test for the authenticated pilot.

Synthetic inputs only. No retries of inference, no model responses in logs.
At most five model calls: generate (one or two), chat, revision, batch.
"""
import base64
import json
import os
import time
import urllib.error
import urllib.request
from verify_pilot import verify, NoRedirect, USER_AGENT
from verify_external import verify_external, EDITOR

MAX_RESPONSE=200000

def nonempty(v,limit):
    return isinstance(v,str) and bool(v.strip()) and len(v)<=limit
def deck_ok(data):
    if not isinstance(data,dict):return False
    slides=data.get('slides')
    if not isinstance(slides,list) or len(slides)!=5:return False
    if not all(isinstance(s,dict) and nonempty(s.get('heading'),180) and
               isinstance(s.get('body'),str) and (i==0 or nonempty(s['body'],440))
               for i,s in enumerate(slides)):return False
    headings={s['heading'].strip().casefold() for s in slides}
    bodies={s['body'].strip().casefold() for s in slides[1:]}
    return len(headings)==5 and len(bodies)==4

def smoke_public(origin,public_daily_calls,opener=None):
    """One explicit, anonymous five-slide request from the public editor origin."""
    if type(public_daily_calls) is not int or not 1<=public_daily_calls<=20:
        raise ValueError('Public generation must be enabled explicitly.')
    opener=opener or urllib.request.build_opener(NoRedirect())
    verify_external(origin,public_daily_calls=public_daily_calls,opener=opener)
    started=time.monotonic()
    request=urllib.request.Request(
        origin+'/api/public/generate',
        data=json.dumps({'topic':'Как работает каталог библиотеки','count':5,
                         'genre':'learning'},ensure_ascii=False).encode('utf-8'),
        headers={'Origin':EDITOR,'Content-Type':'application/json','User-Agent':USER_AGENT},
        method='POST')
    try:
        with opener.open(request,timeout=240) as response:
            if response.status!=200 or response.headers.get('Access-Control-Allow-Origin')!=EDITOR:
                raise RuntimeError('Public generation: unexpected HTTP status or CORS.')
            raw=response.read(MAX_RESPONSE+1)
            if len(raw)>MAX_RESPONSE or not deck_ok(json.loads(raw)):
                raise RuntimeError('Public generation: invalid deck.')
    except urllib.error.HTTPError as error:
        status=error.code
        error.close()
        raise RuntimeError('Public generation: HTTP '+str(status)) from None
    except (urllib.error.URLError,TimeoutError,ValueError,TypeError):
        raise RuntimeError('Public generation: connection or response failure.') from None
    return [{'route':'public-generate','seconds':round(time.monotonic()-started,2),'pass':True}]

def smoke(origin,password,opener=None):
    opener=opener or urllib.request.build_opener(NoRedirect())
    verify(origin,password,opener)
    auth='Basic '+base64.b64encode(('pilot:'+password).encode('ascii')).decode('ascii')
    results=[]
    def call(route,body,validate):
        started=time.monotonic()
        request=urllib.request.Request(
            origin+'/api/public/'+route,
            data=json.dumps(body,ensure_ascii=False).encode('utf-8'),
            headers={'Authorization':auth,'Origin':origin,'Content-Type':'application/json','User-Agent':USER_AGENT},
            method='POST')
        try:
            with opener.open(request,timeout=240) as response:
                if response.status!=200:
                    raise RuntimeError(route+': unexpected HTTP status')
                raw=response.read(MAX_RESPONSE+1)
                if len(raw)>MAX_RESPONSE:
                    raise RuntimeError(route+': response too large')
                data=json.loads(raw)
        except urllib.error.HTTPError as error:
            status=error.code
            error.close()
            raise RuntimeError(route+': HTTP '+str(status)) from None
        except (urllib.error.URLError,TimeoutError,ValueError):
            raise RuntimeError(route+': connection or response failure') from None
        if not isinstance(data,dict) or not validate(data):
            raise RuntimeError(route+': invalid result')
        results.append({'route':route,'seconds':round(time.monotonic()-started,2),'pass':True})

    call('generate',{'topic':'Учебный пример организации библиотеки','count':5,
        'material':'Условный проект: каталог книг, выдача, возврат, проверка доступности.',
        'genre':'learning','task':'Объясни четыре операции без вымышленных чисел.'},deck_ok)
    call('chat',{'question':'Объясни, зачем нужен каталог книг.','context':'','history':[]},
        lambda d:nonempty(d.get('answer'),2500))
    call('revise-text',{'original':'Выпуск составил 120 тонн.','instruction':'Переформулируй, сохрани число и единицу измерения.','limit':100},
        lambda d:nonempty(d.get('text'),100) and '120' in d['text'] and 'тонн' in d['text'].casefold())
    def batch_ok(data):
        rows=data.get('revisions')
        return (isinstance(rows,list) and len(rows)==2 and
                all(isinstance(r,dict) and nonempty(r.get('text'),100) for r in rows) and
                [r.get('id') for r in rows]==[1,2] and
                '120' in rows[0]['text'] and '45' in rows[1]['text'])
    call('revise-batch',{'instruction':'Переформулируй без изменения чисел и единиц.',
        'targets':[{'id':1,'original':'Выпуск — 120 тонн.','limit':100},
                   {'id':2,'original':'Расход — 45 кг.','limit':100}]},batch_ok)
    return results

if __name__=='__main__':
    try:
        if os.environ.get('PUBLIC_SMOKE')=='true':
            results=smoke_public(os.environ.get('PILOT_ORIGIN',''),int(os.environ.get('PUBLIC_DAILY_CALLS','0')))
        else:
            results=smoke(os.environ.get('PILOT_ORIGIN',''),os.environ.get('PILOT_PASSWORD',''))
    except (ValueError,RuntimeError,urllib.error.URLError,TimeoutError) as error:
        # Only known, sanitized errors are reported. Do not retry inference.
        raise SystemExit('Cloud smoke test failed: '+str(error)) from None
    print(json.dumps(results,ensure_ascii=False))
    print('PASS: public generation through the editor API.' if os.environ.get('PUBLIC_SMOKE')=='true' else 'PASS: real generation, chat, revision and batch revision; not a semantic quality certification.')
