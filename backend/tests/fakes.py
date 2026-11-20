"""Server HTTP TIRUAN (lokal, in-process) untuk menguji adapter Kubo, Pinata, Anthropic, dan OpenAI-compatible.

PENTING: ini BUKAN layanan sungguhan. Lulusnya tes terhadap tiruan ini hanya membuktikan bahwa kode klien mengirim permintaan
dengan bentuk yang kita ASUMSIKAN dari dokumentasi API, menangani kegagalan, dan tidak membocorkan kredensial. Kesesuaian dengan
layanan nyata tetap harus diuji dengan konfigurasi dan persetujuan kelompok.
"""
from __future__ import annotations

import json
import threading
import time
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from app.services.ipfs import cid_v1_raw


def parse_multipart(headers, body: bytes) -> dict[str, bytes]:
    msg = BytesParser(policy=policy.default).parsebytes(b"Content-Type: " + headers["Content-Type"].encode() + b"\r\n\r\n" + body)
    return {p.get_param("name", header="content-disposition"): p.get_payload(decode=True) for p in msg.iter_parts()}


class FakeServer:
    def __init__(self, handler_cls):
        self.state = {"mode": "ok", "requests": [], "store": {}, "pinned": set()}
        handler_cls.state = self.state
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.httpd.server_address[1]}"

    @property
    def requests(self):
        return self.state["requests"]

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


class Base(BaseHTTPRequestHandler):
    state: dict = {}

    def log_message(self, *a):  # senyap
        pass

    def _read(self) -> bytes:
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    def _record(self, body=b""):
        u = urlparse(self.path)
        self.state["requests"].append({"method": self.command, "path": u.path, "query": parse_qs(u.query), "headers": {k.lower(): v for k, v in self.headers.items()}, "body": body})
        return u

    def _send(self, code, payload, ctype="application/json"):
        raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _failure_mode(self) -> bool:
        m = self.state["mode"]
        if m == "http500":
            self._send(500, {"error": "internal"})
        elif m == "http401":
            self._send(401, {"error": "unauthorized"})
        elif m == "badjson":
            self._send(200, b"<html>bukan json</html>", "text/html")
        elif m == "slow":
            time.sleep(1.2)
            self._send(200, {})
        else:
            return False
        return True


class KuboHandler(Base):
    def do_POST(self):
        body = self._read()
        u = self._record(body)
        if self._failure_mode():
            return
        if u.path == "/api/v0/add":
            parts = parse_multipart(self.headers, body)
            data = parts["file"]
            cid = "not-a-cid" if self.state["mode"] == "badcid" else cid_v1_raw(data)
            if self.state["mode"] == "nohash":
                return self._send(200, {"Name": "x"})
            self.state["store"][cid] = data
            self.state["pinned"].add(cid)
            return self._send(200, {"Name": "file", "Hash": cid, "Size": str(len(data))})
        if u.path == "/api/v0/pin/ls":
            cid = parse_qs(u.query)["arg"][0]
            if cid in self.state["pinned"]:
                return self._send(200, {"Keys": {cid: {"Type": "recursive"}}})
            return self._send(500, {"Message": f"path '{cid}' is not pinned", "Code": 0, "Type": "error"})
        self._send(404, {})

    def do_GET(self):  # gateway
        self._record()
        if self._failure_mode():
            return
        cid = urlparse(self.path).path.rsplit("/", 1)[-1]
        if cid in self.state["store"]:
            return self._send(200, self.state["store"][cid], "application/octet-stream")
        self._send(404, b"not found", "text/plain")


class PinataHandler(Base):
    JWT = "jwt-TIRUAN-bukan-kredensial"

    def _auth_ok(self):
        return self.headers.get("Authorization") == f"Bearer {self.JWT}"

    def do_POST(self):
        body = self._read()
        self._record(body)
        if not self._auth_ok():
            return self._send(401, {"error": "invalid jwt"})
        if self._failure_mode():
            return
        if urlparse(self.path).path == "/pinning/pinFileToIPFS":
            data = parse_multipart(self.headers, body)["file"]
            cid = cid_v1_raw(data)
            self.state["store"][cid] = data
            self.state["pinned"].add(cid)
            return self._send(200, {"IpfsHash": cid, "PinSize": len(data), "Timestamp": "TIRUAN"})
        self._send(404, {})

    def do_GET(self):
        u = self._record()
        if u.path.startswith("/ipfs/"):  # gateway publik: tanpa autentikasi
            data = self.state["store"].get(u.path.rsplit("/", 1)[-1])
            return self._send(200, data, "application/octet-stream") if data is not None else self._send(404, b"not found", "text/plain")
        if not self._auth_ok():
            return self._send(401, {"error": "invalid jwt"})
        if self._failure_mode():
            return
        if u.path == "/data/pinList":
            h = parse_qs(u.query).get("hashContains", [""])[0]
            rows = [{"ipfs_pin_hash": c} for c in self.state["pinned"] if h in c]
            return self._send(200, {"count": len(rows), "rows": rows})
        self._send(404, {})


class LLMHandler(Base):
    """Meniru bentuk respons Anthropic (/v1/messages) dan OpenAI-compatible (/chat/completions)."""

    def do_POST(self):
        body = self._read()
        u = self._record(body)
        if self._failure_mode():
            return
        req = json.loads(body or b"{}")
        if u.path == "/v1/messages":
            return self._send(200, {"model": req.get("model", "m") + "-TIRUAN", "content": [{"type": "text", "text": " Draf tiruan. "}, {"type": "tool_use", "id": "x"}]})
        if u.path.endswith("/chat/completions"):
            if self.state["mode"] == "nochoices":
                return self._send(200, {"choices": []})
            return self._send(200, {"model": req.get("model", "m") + "-TIRUAN", "choices": [{"message": {"role": "assistant", "content": " Draf tiruan OA. "}}]})
        self._send(404, {})
