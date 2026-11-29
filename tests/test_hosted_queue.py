"""Admission queue is bounded, FIFO, expires and releases slots after failures."""
import sys
import threading
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from hosted_gateway import Admission

def until(predicate, timeout=2):
    end=time.monotonic()+timeout
    while not predicate():
        if time.monotonic()>=end:
            raise AssertionError('condition did not become true')
        time.sleep(.005)

q=Admission(max_waiters=2,wait_seconds=2,min_interval=0)
assert q.acquire()
order=[]
first=threading.Event()
release_first=threading.Event()
def work(name):
    if not q.acquire():
        order.append('rejected-'+name)
        return
    try:
        order.append(name)
        if name=='first':
            first.set()
            assert release_first.wait(2)
    finally:
        q.release()
a=threading.Thread(target=work,args=('first',))
b=threading.Thread(target=work,args=('second',))
a.start()
until(lambda:q.snapshot()==(True,1))
b.start()
until(lambda:q.snapshot()==(True,2))
assert not q.acquire()
q.release()
assert first.wait(2)
assert order==['first'],order
release_first.set()
a.join(3);b.join(3)
assert not a.is_alive() and not b.is_alive()
assert order==['first','second'],order
assert q.snapshot()==(False,0)
assert q.acquire()
q.release()

q=Admission(max_waiters=1,wait_seconds=.05,min_interval=0)
assert q.acquire()
result=[]
t=threading.Thread(target=lambda:result.append(q.acquire()))
t.start();t.join(2)
assert result==[False]
assert q.snapshot()==(True,0)
q.release()
assert q.acquire()
q.release()
q=Admission(max_waiters=1,wait_seconds=.5,min_interval=.08)
assert q.acquire();q.release()
before=time.monotonic()
assert q.acquire()
assert time.monotonic()-before>=.055
q.release()
print('PASS: bounded FIFO queue, overflow, expiry, cooldown and reusable slot')

# A disconnected waiter must not retain a scarce queue position.
q=Admission(max_waiters=1,wait_seconds=5,min_interval=0)
assert q.acquire()
stop=threading.Event(); result=[]
t=threading.Thread(target=lambda:result.append(q.acquire(stop.is_set)))
t.start(); until(lambda:q.snapshot()==(True,1))
stop.set(); t.join(1.5)
assert not t.is_alive() and result==[False],result
assert q.snapshot()==(True,0)
q.release()
assert not q.acquire(stop.is_set)
assert q.snapshot()==(False,0)
print('PASS: cancelled queued requests release their position without running')
