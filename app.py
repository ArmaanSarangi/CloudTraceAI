import os,json,time,urllib.request,urllib.error,threading
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
from datetime import datetime,timezone
ROOT=Path(__file__).parent
fault='normal'; approved=False; report=None; evidence=[]
SCENARIOS={'normal':'Healthy','database':'Database unavailable','latency':'Payment latency','config':'Order configuration error'}
def call(port,path='/'):
    start=time.monotonic()
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}{path}',timeout=2) as r: return r.status,round((time.monotonic()-start)*1000),json.load(r)
    except Exception as e: return getattr(e,'code',503),round((time.monotonic()-start)*1000),{'error':str(e)}
class Service(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        name=self.server.name; code=200; msg='Request completed'; downstream=None
        if name=='database' and fault=='database': code=503; msg='Database connection refused'
        if name=='payment':
            if fault=='latency': time.sleep(.65); code=504; msg='Payment deadline exceeded'
            else:
                downstream=call(8763); code=200 if downstream[0]==200 else 502; msg='Database dependency failed' if code!=200 else msg
        if name=='order':
            if fault=='config': code=500; msg='Invalid payment endpoint configuration'
            else:
                downstream=call(8762); code=200 if downstream[0]==200 else 502; msg='Payment dependency failed' if code!=200 else msg
        data=json.dumps({'service':name,'message':msg,'downstream':downstream}).encode(); self.send_response(code); self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(data)
def probe():
    global evidence
    evidence=[]
    for i,(name,port) in enumerate([('database',8763),('payment',8762),('order',8761)],1):
        status,ms,data=call(port); evidence.append({'id':f'E{i}','service':name,'status':status,'ms':ms,'detail':data,'time':datetime.now(timezone.utc).isoformat()})
    return evidence
def gemini(prompt,key):
    if not key: raise ValueError('Gemini API key not configured')
    model=os.getenv('GEMINI_MODEL','gemini-2.5-flash')
    req=urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',data=json.dumps({'contents':[{'parts':[{'text':prompt}]}]}).encode(),headers={'Content-Type':'application/json','x-goog-api-key':key})
    with urllib.request.urlopen(req,timeout=35) as r: return json.load(r)['candidates'][0]['content']['parts'][0]['text']
def local():
    for e in evidence:
        if e['status']!=200: return f"Likely faulty service: {e['service']}. Evidence [{e['id']}]: HTTP {e['status']}, {e['ms']} ms. Inspect this service first. Hypothesis only; approval and retest required."
    return 'All observed probes succeeded. No fault established.'
class App(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send(self,data,code=200):
        b=json.dumps(data).encode(); self.send_response(code); self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path=='/':
            b=(ROOT/'index.html').read_bytes(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.end_headers(); self.wfile.write(b)
        else: self.send({'fault':fault,'evidence':evidence,'report':report,'approved':approved})
    def do_POST(self):
        global fault,approved,report
        try:
            d=json.loads(self.rfile.read(int(self.headers.get('Content-Length',0))) or b'{}'); action=self.path[1:]; key=d.get('key') or os.getenv('GEMINI_API_KEY','')
            if action=='inject':
                if d.get('fault') not in SCENARIOS: raise ValueError('Unknown scenario')
                fault=d['fault']; approved=False; report=None; probe()
            elif action=='investigate':
                probe(); prompt='You are a cloud incident investigator. Use only the following telemetry. Cite evidence IDs, rank hypotheses, state uncertainty, suggest a safe test. Never claim a confirmed cause without verification. '+json.dumps(evidence)
                try: report={'text':gemini(prompt,key),'mode':'Gemini'}
                except Exception as e: report={'text':local(),'mode':'Local fallback','warning':str(e)}
            elif action=='approve':
                if not report: raise ValueError('Investigate first')
                approved=True
            elif action=='reject': approved=False
            elif action=='verify':
                if not approved: raise ValueError('Explicit approval required')
                before=probe(); old=fault; fault='normal'; after=probe(); fault=old; probe(); approved=False
                return self.send({'before':before,'after':after,'note':'Controlled local reset test; original fault restored. No production changes.'})
            elif action=='ask':
                q=str(d.get('question',''))[:2000]; context=json.dumps({'evidence':evidence,'report':report}); prompt='Answer basic questions about CloudTrace AI, an isolated local microservice investigation demo with evidence, human approval and reset tests. Use this context; admit unknowns. Do not invent results. '+context+'\nQuestion: '+q
                try: return self.send({'text':gemini(prompt,key),'mode':'Gemini'})
                except Exception:
                    q=q.lower(); ans=local() if any(w in q for w in ['cause','fault','evidence','incident']) else 'CloudTrace AI probes three local HTTP services, investigates evidence, and requires human approval before a controlled reset test. Configure a Gemini API key for open-ended Q&A.'
                    return self.send({'text':ans,'mode':'Local FAQ fallback'})
            else: raise ValueError('Unknown action')
            self.send({'fault':fault,'evidence':evidence,'report':report,'approved':approved})
        except Exception as e: self.send({'error':str(e)},400)
if __name__=='__main__':
    for name,port in [('database',8763),('payment',8762),('order',8761)]:
        s=ThreadingHTTPServer(('127.0.0.1',port),Service); s.name=name; threading.Thread(target=s.serve_forever,daemon=True).start()
    probe(); print('CloudTrace AI: http://localhost:8760',flush=True); ThreadingHTTPServer(('127.0.0.1',8760),App).serve_forever()
