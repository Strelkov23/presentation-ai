"""Restricted same-origin generation gateway, separate from the local editor API.

Bind to loopback. Run behind a TLS reverse proxy with IP rate limits. The
operator preloads a fixed model in local Ollama. Do not expose Ollama publicly.
"""
import json
import os
import re
import select
import socket
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import server

MAX_BODY = 100_000
ALLOWED = {'topic', 'count', 'material', 'audience', 'task', 'required_terms', 'genre'}
MODEL = os.environ.get('PRESENTATION_HOSTED_MODEL', '')
PUBLIC_ORIGIN = os.environ.get('PRESENTATION_PUBLIC_ORIGIN', '')
class Admission:
    """One inference at a time; bounded FIFO waiting, with finite deadlines."""
    def __init__(self, max_waiters=2, wait_seconds=30.0, min_interval=5.0):
        self.cv = threading.Condition()
        self.waiters = deque()
        self.running = False
        self.last_start = None
        self.max_waiters = max_waiters
        self.wait_seconds = wait_seconds
        self.min_interval = min_interval

    def _cooldown(self, now):
        return 0.0 if self.last_start is None else max(0.0, self.min_interval - (now-self.last_start))

    def acquire(self, cancelled=lambda: False):
        with self.cv:
            if cancelled():
                return False
            now = time.monotonic()
            if not self.running and not self.waiters and self._cooldown(now) <= 0:
                self.running = True
                self.last_start = now
                return True
            if len(self.waiters) >= self.max_waiters or self.wait_seconds <= 0:
                return False
            ticket = object()
            self.waiters.append(ticket)
            deadline = now + self.wait_seconds
            try:
                while True:
                    now = time.monotonic()
                    remaining = deadline-now
                    if remaining <= 0 or cancelled():
                        return False
                    cooldown = self._cooldown(now)
                    if self.waiters[0] is ticket and not self.running and cooldown <= 0:
                        self.waiters.popleft()
                        self.running = True
                        self.last_start = now
                        return True
                    delay = min(remaining, cooldown) if cooldown > 0 else remaining
                    # Poll disconnects even if the running request never notifies.
                    self.cv.wait(min(delay, 0.25))
            finally:
                if ticket in self.waiters:
                    self.waiters.remove(ticket)
                    self.cv.notify_all()

    def release(self):
        with self.cv:
            if not self.running:
                raise RuntimeError('No admitted request')
            self.running = False
            self.cv.notify_all()

    def snapshot(self):
        with self.cv:
            return self.running, len(self.waiters)

ADMISSION = Admission()

def payload(data, model):
    if not isinstance(data, dict) or set(data) - ALLOWED:
        raise ValueError('Некорректные поля запроса.')
    if not model or re.search('cloud', model, re.I):
        raise ValueError('Серверная модель не настроена.')
    if type(data.get('count')) is not int or data['count'] not in (5,10,15,20):
        raise ValueError('Выберите 5, 10, 15 или 20 слайдов.')
    out = {'count': data['count'], 'model': model, 'mode': 'refine'}
    for key, limit in {'topic':180,'material':20000,'audience':160,'task':1200,'required_terms':600,'genre':30}.items():
        value = data.get(key, 'auto' if key == 'genre' else '')
        if not isinstance(value, str) or len(value) > limit:
            raise ValueError('Некорректное поле: '+key)
        out[key] = value.strip()
    if not out['topic'] or out['genre'] not in server.pipeline.GENRES:
        raise ValueError('Укажите тему и допустимый жанр.')
    return out

def revision_payload(data, model):
    if not isinstance(data, dict) or set(data) != {'original','instruction','limit'}:
        raise ValueError('Некорректные поля правки.')
    if not model or re.search('cloud', model, re.I):
        raise ValueError('Серверная модель не настроена.')
    limit=data['limit']
    if type(limit) is not int or not 1<=limit<=1500:
        raise ValueError('Некорректный лимит.')
    return {'model':model,'limit':limit,
            'original':server.text(data['original'],limit,'исходный текст',True),
            'instruction':server.text(data['instruction'],1000,'задание',True)}


def checked_revision(result, request):
    if not isinstance(result,dict):
        raise ValueError('Некорректная правка.')
    revised=server.text(result.get('text'),request['limit'],'новый текст',True)
    server.revision_integrity(request['original'],revised)
    return {'text':revised,'limitations':'Проверены числа и структура. Проверьте смысл и факты.'}


def checked_result(result, count):
    slides = result.get('slides') if isinstance(result, dict) else None
    if not isinstance(slides, list) or len(slides) != count:
        raise ValueError('Модель не завершила все слайды.')
    seen_h, seen_b = set(), set()
    for i, s in enumerate(slides):
        if not isinstance(s, dict):
            raise ValueError('Некорректный слайд.')
        h, b = s.get('heading'), s.get('body')
        if not isinstance(h,str) or not h.strip() or len(h)>180 or not isinstance(b,str) or len(b)>1500 or (i and not b.strip()):
            raise ValueError('Модель вернула незаполненный слайд.')
        hk, bk = h.strip().casefold(), ' '.join(b.casefold().split())
        if hk in seen_h or (i and bk in seen_b):
            raise ValueError('Модель вернула повторяющиеся слайды.')
        seen_h.add(hk)
        if i: seen_b.add(bk)
    report = result.get('report') or {}
    if report.get('generation_result', {}).get('response_status') == 'incomplete':
        raise ValueError('Модель сообщила о незавершённом ответе.')
    # The full local report may contain source excerpts and implementation
    # diagnostics. Return only relevant coverage fields.
    return {'slides':slides,'report':{'term_coverage':report.get('term_coverage')}}

class Handler(BaseHTTPRequestHandler):
    server_version = 'PresentationAI'
    sys_version = ''
    def setup(self):
        super().setup()
        self.connection.settimeout(10)
    def log_message(self, fmt, *args):
        # Never log request bodies, prompts, model output or document excerpts.
        pass
    def reply(self, status, data):
        raw = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        try: self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError): pass
    def disconnected(self):
        # The reverse proxy closes the upstream socket when its client leaves.
        # Peek without consuming data; an already buffered request is not EOF.
        try:
            readable, _, _ = select.select([self.connection], [], [], 0)
            return bool(readable and not self.connection.recv(1, socket.MSG_PEEK))
        except (ConnectionResetError, BrokenPipeError):
            return True
        except OSError:
            return False
    def do_GET(self):
        if self.path != '/api/public/status':
            return self.reply(404,{'error':'Не найдено.'})
        try:
            ready = bool(MODEL and MODEL in server.models())
        except Exception:
            ready = False
        return self.reply(200,{'ready':ready})
    def do_POST(self):
        if self.path not in ('/api/public/generate','/api/public/revise-text','/api/public/revise-batch','/api/public/chat'):
            return self.reply(404,{'error':'Не найдено.'})
        revision=self.path=='/api/public/revise-text'
        batch=self.path=='/api/public/revise-batch'
        chat=self.path=='/api/public/chat'
        if not PUBLIC_ORIGIN or self.headers.get('Origin') != PUBLIC_ORIGIN:
            return self.reply(403,{'error':'Запрещённый источник.'})
        if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length', [])) != 1:
            return self.reply(400,{'error':'Некорректная длина запроса.'})
        if self.headers.get('Content-Type','').split(';')[0] != 'application/json':
            return self.reply(415,{'error':'Ожидается JSON.'})
        try: size = int(self.headers.get('Content-Length','0'))
        except ValueError: size = 0
        if not 0 < size <= MAX_BODY:
            return self.reply(413,{'error':'Недопустимый размер запроса.'})
        # Parse and validate before competing for the scarce inference slot.
        try:
            raw = self.rfile.read(size)
            if len(raw) != size:
                return self.reply(400,{'error':'Запрос получен не полностью.'})
            request = (server.chat_payload if chat else server.batch_revision_payload if batch else revision_payload if revision else payload)(json.loads(raw), MODEL)
        except (ValueError,TypeError,UnicodeError):
            return self.reply(422,{'error':'Некорректное задание.'})
        except OSError:
            return self.reply(408,{'error':'Превышено время получения запроса.'})
        if not ADMISSION.acquire(self.disconnected):
            if self.disconnected():
                return
            return self.reply(429,{'error':'Все места заняты. Повторите запрос немного позже.'})
        try:
            try:
                transport=lambda path, body: server.hosted_model_call(path, body, self.disconnected)
                if chat:
                    result=server.checked_chat(server.assistant_chat(request,cancel_check=self.disconnected,transport=transport))
                elif batch:
                    result=server.checked_batch_revision(server.revise_batch(request,cancel_check=self.disconnected,transport=transport),request)
                elif revision:
                    result=checked_revision(server.revise_text(request,cancel_check=self.disconnected,transport=transport),request)
                else:
                    result=checked_result(server.generate(request,cancel_check=self.disconnected,transport=transport),request['count'])
                if self.disconnected():
                    return
            except server.GenerationCancelled:
                return
            except server.GenerationDeadline:
                status,result=504,{'error':'Превышено время генерации. Повторите запрос позже.'}
            except (ValueError,KeyError,TypeError):
                status,result=422,{'error':'Модель не завершила ответ.' if chat else 'Модель не вернула корректную правку.' if revision or batch else 'Модель не завершила корректную презентацию. Попробуйте ещё раз.'}
            except Exception:
                status,result=503,{'error':'Серверная нейросеть временно недоступна.'}
            else:
                status=200
        finally:
            # Release scarce inference capacity before publishing the response.
            # Slow clients must not occupy the model after computation is done.
            ADMISSION.release()
        if not self.disconnected():
            return self.reply(status,result)

if __name__ == '__main__':
    if not MODEL or not re.fullmatch(r'https://[^/?#]+', PUBLIC_ORIGIN):
        raise SystemExit('Configure PRESENTATION_HOSTED_MODEL and PRESENTATION_PUBLIC_ORIGIN (HTTPS).')
    ThreadingHTTPServer(('127.0.0.1',8766),Handler).serve_forever()
