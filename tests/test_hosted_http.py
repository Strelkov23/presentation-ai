"""Real loopback HTTP contract; model calls are replaced by deterministic fixtures."""
import json
import sys
import threading
import http.client
from pathlib import Path
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import hosted_gateway as h
h.MODEL='operator-model'
h.PUBLIC_ORIGIN='https://slides.example.org'
h.ADMISSION=h.Admission(max_waiters=0,min_interval=0)
h.server.models=lambda:['operator-model']
seen=[]
def fake(data, *, cancel_check=None, transport=None):
    seen.append(data)
    return {'slides':[{'heading':f'Слайд {i}','body':f'Тезис {i}' if i else ''} for i in range(data['count'])]}
h.server.generate=fake
class CheckedHandler(h.Handler):
    def reply(self,status,data):
        if self.path in ('/api/public/generate','/api/public/revise-text','/api/public/revise-batch','/api/public/chat') and status in (200,504,503):
            assert h.ADMISSION.snapshot()==(False,0), 'Inference slot must be free before sending its response'
        return super().reply(status,data)
server=ThreadingHTTPServer(('127.0.0.1',0),CheckedHandler)
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
def request(method,path,body=None,headers=None):
    connection=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
    try:
        connection.request(method,path,body=body,headers=headers or {})
        response=connection.getresponse()
        return response.status,json.loads(response.read())
    finally: connection.close()
headers={'Origin':h.PUBLIC_ORIGIN,'Content-Type':'application/json'}
payload=json.dumps({'topic':'Тест','count':5})
try:
    assert request('GET','/api/public/status')==(200,{'ready':True})
    assert request('GET','/api/models')[0]==404
    assert request('POST','/api/public/generate',payload,{'Content-Type':'application/json'})[0]==403
    assert request('POST','/api/public/generate',payload,{**headers,'Content-Type':'text/plain'})[0]==415
    assert request('POST','/api/public/generate','x'*100001,headers)[0]==413
    assert request('POST','/api/public/generate','{',headers)[0]==422
    assert request('POST','/api/public/generate',json.dumps({'topic':'Тест','count':5,'model':'client'}),headers)[0]==422
    assert h.ADMISSION.acquire()
    try: assert request('POST','/api/public/generate',payload,headers)[0]==429
    finally: h.ADMISSION.release()
    status,deck=request('POST','/api/public/generate',payload,headers)
    assert status==200 and len(deck['slides'])==5
    assert len(seen)==1 and seen[0]['model']=='operator-model'
    assert request('POST','/api/knowledge/list',payload,headers)[0]==404
    h.server.generate=lambda _, **kwargs: {'slides':[]}
    assert request('POST','/api/public/generate',payload,headers)[0]==422
    def deadline(_, **kwargs):
        raise h.server.GenerationDeadline()
    h.server.generate=deadline
    assert request('POST','/api/public/generate',payload,headers)[0]==504
    assert h.ADMISSION.snapshot()==(False,0)
    chat={'question':'Объясни тезис','history':[],'context':'Выпуск 120 тонн.'}
    h.server.assistant_chat=lambda data,**kwargs:{'answer':'Пояснение','internal':'private'}
    status,result=request('POST','/api/public/chat',json.dumps(chat),headers)
    assert status==200 and result['answer']=='Пояснение' and 'internal' not in result
    assert request('POST','/api/public/chat',json.dumps({**chat,'model':'client'}),headers)[0]==422
    assert request('POST','/api/public/chat',json.dumps({**chat,'history':[{'role':'system','content':'test'}]}),headers)[0]==422
    revision={'original':'Рост +5%.','instruction':'Уточни','limit':100}
    endpoint='/api/public/revise-text'
    h.server.revise_text=lambda data,**kwargs:{'text':'Выпуск вырос на +5%.','internal':'private'}
    status,result=request('POST',endpoint,json.dumps(revision),headers)
    assert status==200 and result['text']=='Выпуск вырос на +5%.' and 'internal' not in result
    assert request('POST',endpoint,json.dumps(revision),{'Content-Type':'application/json'})[0]==403
    assert request('POST',endpoint,json.dumps({**revision,'model':'client'}),headers)[0]==422
    assert request('POST',endpoint,json.dumps({**revision,'limit':True}),headers)[0]==422
    h.server.revise_text=lambda data,**kwargs:{'text':'Рост -5%.'}
    assert request('POST',endpoint,json.dumps(revision),headers)[0]==422
    assert h.ADMISSION.acquire()
    try: assert request('POST',endpoint,json.dumps(revision),headers)[0]==429
    finally: h.ADMISSION.release()
    batch={'instruction':'Уточни','targets':[{'id':2,'original':'Рост +5%.','limit':100},{'id':3,'original':'Выпуск 7 тонн.','limit':100}]}
    endpoint='/api/public/revise-batch'
    h.server.revise_batch=lambda data,**kwargs:{'revisions':[{'id':2,'text':'Увеличение +5%.'},{'id':3,'text':'Объём выпуска 7 тонн.'}]}
    assert request('POST',endpoint,json.dumps(batch),headers)[0]==200
    assert request('POST',endpoint,json.dumps({**batch,'model':'client'}),headers)[0]==422
    h.server.revise_batch=lambda data,**kwargs:{'revisions':[{'id':2,'text':'Увеличение +6%.'},{'id':3,'text':'Объём выпуска 7 тонн.'}]}
    assert request('POST',endpoint,json.dumps(batch),headers)[0]==422
    print('PASS: real HTTP boundary, 403/413/415/422/429, fixed model, valid response')
finally:
    server.shutdown();server.server_close();thread.join(timeout=3)
