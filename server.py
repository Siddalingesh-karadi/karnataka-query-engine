"""Web server for the Karnataka District Backward-Chaining Query Engine.

Run: python server.py (or python3 server.py)
Then open: http://127.0.0.1:8000
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import engine

WEB_DIR = Path(__file__).resolve().parent / "web"

CONTENT_TYPES = {
    ".html": "text/html",
    ".css": "text/css",
    ".js": "application/javascript",
    ".json": "application/json",
    ".svg": "image/svg+xml",
}


def build_graph_payload():
    """Return all 31 districts, divisions, coastal flags, borders, and caveats."""
    return engine.metadata()


def _extract_highlights(query_text, result):
    """Extract matched districts and route paths from query text and bindings."""
    routes = []
    answer_districts = []
    for binding in result.get("bindings", []):
        for val in binding.values():
            if " -> " in val:
                steps = [s.strip() for s in val.split(" -> ") if s.strip()]
                routes.append(steps)
            elif val in engine.KNOWN_DISTRICTS and val not in answer_districts:
                answer_districts.append(val)

    # Also include concrete districts explicitly named in the query itself.
    query_districts = []
    for token in query_text.replace("(", " ").replace(")", " ").replace(",", " ").split():
        clean = token.strip().rstrip(".")
        if clean in engine.KNOWN_DISTRICTS and clean not in query_districts:
            query_districts.append(clean)

    return {
        "query_districts": query_districts,
        "answer_districts": answer_districts,
        "routes": routes,
    }


def answer_query(q):
    """Execute a query with proof-tree generation and return a JSON-serializable dict."""
    try:
        result = engine.query_with_proof(q)
        result["highlights"] = _extract_highlights(q, result)
        return result
    except ValueError as err:
        return {"error": str(err)}
    except Exception as err:
        return {"error": f"Unexpected engine error: {err}"}


class Handler(BaseHTTPRequestHandler):
    """HTTP request handler serving static web assets and JSON query endpoints."""

    def log_message(self, format, *args):
        # Keep console output clean and readable during local runs and tests.
        pass

    def _send_bytes(self, status, content_type, data):
        try:
            self.send_response(status)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        url = urlparse(self.path)
        path = url.path

        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return

        if path == "/graph":
            payload = json.dumps(build_graph_payload()).encode("utf-8")
            self._send_bytes(200, "application/json", payload)
            return

        if path == "/query":
            q = parse_qs(url.query).get("q", [""])[0][:400]
            payload = json.dumps(answer_query(q)).encode("utf-8")
            self._send_bytes(200, "application/json", payload)
            return

        rel = "index.html" if path == "/" else path.lstrip("/")
        target = (WEB_DIR / rel).resolve()
        try:
            target.relative_to(WEB_DIR)
        except ValueError:
            self.send_error(403)
            return

        if not target.is_file():
            self.send_error(404)
            return

        ext = target.suffix.lower()
        ctype = CONTENT_TYPES.get(ext) or mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        self._send_bytes(200, ctype, target.read_bytes())


def run_server(host=None, port=None):
    if host is None:
        host = os.environ.get("HOST") or ("0.0.0.0" if "PORT" in os.environ else "127.0.0.1")
    if port is None:
        port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Karnataka Query Engine running at http://{host}:{port}  (Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
