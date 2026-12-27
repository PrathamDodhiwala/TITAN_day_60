import argparse,json,threading,webbrowser
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
import engine
ROOT=Path(__file__).resolve().parent
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(ROOT/'web'),**kw)
 def send_json(self,data,status=200):
  b=json.dumps(engine.clean(data),allow_nan=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b)
 def do_GET(self):
  if self.path=='/api/initial':self.send_json(INITIAL)
  elif self.path=='/api/validation':
   path=ROOT/'finance/validation/validation_cases.csv';b=path.read_bytes();self.send_response(200);self.send_header('Content-Type','text/csv');self.send_header('Content-Disposition','attachment; filename="reference_validation.csv"');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
  else:super().do_GET()
 def do_POST(self):
  try:
   length=int(self.headers.get('Content-Length','0'));assert 0<length<=32768,'Invalid payload size'
   q=json.loads(self.rfile.read(length));routes={'/api/calculate':engine.calculate,'/api/simulate':engine.simulate,'/api/optimise':engine.optimise,'/api/valuation':engine.valuation}
   if self.path not in routes:self.send_json({'error':'Unknown endpoint'},404);return
   self.send_json(routes[self.path](q))
  except (ValueError,KeyError,TypeError,AssertionError) as e:self.send_json({'error':str(e)},400)
  except Exception as e:self.send_json({'error':str(e)},500)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8060);p.add_argument('--no-browser',action='store_true');a=p.parse_args()
 try:server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler)
 except OSError:raise SystemExit(f'Port {a.port} already in use. Close that project or run python app.py --port 8160. Browser not opened.')
 INITIAL=engine.clean(engine.initial());url=f'http://127.0.0.1:{a.port}/';print('TITAN ready:',url,flush=True)
 if not a.no_browser:threading.Timer(.5,lambda:webbrowser.open_new_tab(url)).start()
 try:server.serve_forever()
 except KeyboardInterrupt:server.server_close()
