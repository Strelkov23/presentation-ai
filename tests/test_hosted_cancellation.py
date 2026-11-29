"""Cooperative generation boundaries and real loopback disconnect detection."""
import socket
import sys
import threading
import time
from pathlib import Path
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import hosted_gateway as h
import server

calls=[]
stop=threading.Event()
original=server.local_api
try:
    def fake(path,payload=None):
        calls.append(path)
        stop.set()
        return {'response':'fixture'}
    server.local_api=fake
    check,call=server.generation_call(stop.is_set)
    for _ in range(2):
        try: call('/api/generate',{})
        except server.GenerationCancelled: pass
        else: raise AssertionError('cancel ignored')
    assert calls==['/api/generate'],calls
finally:
    server.local_api=original

h.MODEL='operator-model'; h.PUBLIC_ORIGIN='https://slides.example.org'
h.ADMISSION=h.Admission(max_waiters=1,wait_seconds=5,min_interval=0)
assert h.ADMISSION.acquire()
listener=ThreadingHTTPServer(('127.0.0.1',0),h.Handler)
worker=threading.Thread(target=listener.serve_forever,daemon=True);worker.start()
client=socket.create_connection(listener.server_address,timeout=2)
try:
    body=b'{"topic":"Test","count":5}'
    client.sendall((f'POST /api/public/generate HTTP/1.1\r\nHost: localhost\r\nOrigin: {h.PUBLIC_ORIGIN}\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n').encode()+body)
    def until(expected):
        deadline=time.monotonic()+2
        while h.ADMISSION.snapshot()!=expected:
            if time.monotonic()>=deadline: raise AssertionError(h.ADMISSION.snapshot())
            time.sleep(.01)
    until((True,1))
    client.close()
    until((True,0))
finally:
    client.close();h.ADMISSION.release();listener.shutdown();listener.server_close();worker.join(2)
print('PASS: no further model calls after cancellation; disconnected HTTP waiter removed')
