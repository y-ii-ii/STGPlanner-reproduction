"""Compressed, lossless safety input/command evidence, outside the control loop."""
import gzip,json,queue,threading
class SafetyRecorder:
 def __init__(self,path):
  self.q=queue.Queue(2000);self.error=None;self.count=0;self.finished=False;self.path=path;self.thread=threading.Thread(target=self.worker,daemon=True);self.thread.start()
 def put(self,kind,**row):
  try:self.q.put_nowait(dict(kind=kind,**row))
  except queue.Full:self.error='safety_evidence_queue_full'
 def worker(self):
  try:
   with gzip.open(self.path,'wt',encoding='utf-8',compresslevel=1) as fp:
    while True:
     row=self.q.get()
     if row is None:break
     fp.write(json.dumps(row,separators=(',',':'))+'\n');self.count+=1
   self.finished=True
  except Exception as e:self.error=str(e)
 def close(self):
  self.q.put(None,timeout=2);self.thread.join(3)
  return dict(rows=self.count,finished=self.finished,error=self.error)
