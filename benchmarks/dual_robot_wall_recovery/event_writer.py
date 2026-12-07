"""Nonblocking event persistence. Disk/console latency must not stall command admission."""
import json,queue,threading
class EventWriter:
 def __init__(self,fp):
  self.fp=fp;self.q=queue.Queue(5000);self.error=None;self.thread=threading.Thread(target=self.worker,daemon=True);self.thread.start()
 def put(self,row):
  text=json.dumps(row)
  try:self.q.put_nowait(text)
  except queue.Full:self.error='event_queue_full'
 def worker(self):
  try:
   while True:
    item=self.q.get()
    if item is None:return
    if isinstance(item,threading.Event):self.fp.flush();item.set();continue
    self.fp.write(item+'\n');self.fp.flush()
  except Exception as e:self.error=str(e)
 def flush(self,timeout=3.):
  done=threading.Event();self.q.put(done,timeout=1.);return done.wait(timeout)
 def close(self):self.q.put(None,timeout=1.);self.thread.join(3.);return not self.thread.is_alive() and self.error is None
