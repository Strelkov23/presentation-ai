"""Use real loopback sockets to test cancellation before headers and during body."""
import json
import socket
import sys
import threading
import time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

entered=threading.Event()
closed=threading.Event()
class Model(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        mode=body['mode']
        if mode=='normal':
            raw=b'{"response":"ok","done":true}'
            self.send_response(200);self.send_header('Content-Length',str(len(raw)))
            self.end_headers();self.wfile.write(raw)
            return
        if mode=='body':
            self.send_response(200);self.send_header('Content-Length','100')
            self.end_headers();self.wfile.write(b'{');self.wfile.flush()
        entered.set()
        self.connection.settimeout(3)
        try:
            if not self.connection.recv(1): closed.set()
        except (ConnectionResetError,BrokenPipeError):
            closed.set()
        except OSError:
            pass

listener=ThreadingHTTPServer(('127.0.0.1',0),Model)
worker=threading.Thread(target=listener.serve_forever,daemon=True);worker.start()
def invoke(mode,cancel,timeout=3):
    return server.hosted_model_call('/api/generate',{'mode':mode},cancel,
                                    timeout=timeout,port=listener.server_port)
try:
    assert invoke('normal',lambda:False)=={'response':'ok','done':True}
    for mode in ('headers','body'):
        entered.clear();closed.clear()
        stop=threading.Event();errors=[]
        def run():
            try: invoke(mode,stop.is_set)
            except Exception as exc: errors.append(exc)
        task=threading.Thread(target=run,daemon=True);task.start()
        assert entered.wait(2),mode
        before=time.monotonic();stop.set()
        task.join(2)
        assert not task.is_alive(),mode
        assert len(errors)==1 and isinstance(errors[0],server.GenerationCancelled),errors
        assert time.monotonic()-before<2,mode
        assert closed.wait(2),mode
    entered.clear();closed.clear()
    before=time.monotonic()
    try: invoke('headers',lambda:False,timeout=.4)
    except server.GenerationDeadline: pass
    else: raise AssertionError('deadline ignored')
    assert time.monotonic()-before<2
    assert closed.wait(2)
    assert invoke('normal',lambda:False)['done']
finally:
    listener.shutdown();listener.server_close();worker.join(2)
print('PASS: successful response, cancellation before headers/during body, wall deadline, connection reuse')
