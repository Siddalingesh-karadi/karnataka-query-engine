"""Web interface. Run: python3 server.py  then open http://localhost:8000"""
import contextlib, io, json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import engine

PAGE = Path(__file__).parent / "web" / "index.html"

def graph():
    return [[h[1], h[2]] for h, _ in engine.KB if h[0] == "border"]

def answer(q):
    log = io.StringIO()
    try:
        with contextlib.redirect_stdout(log):
            answers = engine.query(q, trace=True)
        return {"answers": answers, "trace": log.getvalue().splitlines()[:200]}
    except Exception as e:
        return {"error": str(e)}

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            body, kind = PAGE.read_bytes(), "text/html"
        elif url.path == "/graph":
            body, kind = json.dumps(graph()).encode(), "application/json"
        elif url.path == "/query":
            q = parse_qs(url.query).get("q", [""])[0][:200]
            body, kind = json.dumps(answer(q)).encode(), "application/json"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    print("Open http://localhost:8000  (Ctrl+C to stop)")
    HTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
