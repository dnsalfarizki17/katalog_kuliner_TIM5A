import json, os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OUT = r"D:\katalog-kuliner\AI\dataset\_work\harvest.jsonl"

class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")

    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()

    def do_GET(self):
        from urllib.parse import urlparse, parse_qs
        qs = parse_qs(urlparse(self.path).query)
        try:
            data = json.loads(qs.get("d", ["{}"])[0])
            items = data if isinstance(data, list) else [data]
            with open(OUT, "a", encoding="utf-8") as f:
                for it in items:
                    f.write(json.dumps(it, ensure_ascii=False) + "\n")
            ok = f"ok {len(items)}"
        except Exception as e:
            ok = "ERR " + str(e)
        self.send_response(200); self._cors(); self.end_headers()
        self.wfile.write(ok.encode())

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(n).decode("utf-8", "replace")
        try:
            data = json.loads(raw)
            items = data if isinstance(data, list) else [data]
            with open(OUT, "a", encoding="utf-8") as f:
                for it in items:
                    f.write(json.dumps(it, ensure_ascii=False) + "\n")
            ok = f"{len(items)}"
        except Exception as e:
            ok = "ERR " + str(e)
        self.send_response(200); self._cors(); self.end_headers()
        self.wfile.write(ok.encode())

    def log_message(self, *a):
        pass

ThreadingHTTPServer(("127.0.0.1", 8765), H).serve_forever()
