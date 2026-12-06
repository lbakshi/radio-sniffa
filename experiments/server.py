import csv, json, urllib.request
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
ROOT=Path(__file__).resolve().parent
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT),**kwargs)
    def do_GET(self):
        if self.path=='/api/signals':
            try:
                with urllib.request.urlopen('http://127.0.0.1:8765/data',timeout=2) as response: data=response.read()
                status=200
            except Exception: data=b'{"error":"Scanner not available"}'; status=503
            self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(data)
        elif self.path=='/api/matrix':
            with open(ROOT/'fly_matrix.csv') as f: rows=list(csv.reader(f))
            matrix=[[float(x) for x in row[1:]] for row in rows[1:]]
            data=json.dumps(matrix).encode(); self.send_response(200); self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(data)
        else: super().do_GET()
    def log_message(self,*args): pass
if __name__=='__main__':
    print('Open http://127.0.0.1:8766',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8766),Handler).serve_forever()
