#!/usr/bin/env python3
"""Thin bridge between the browser and the C engine. No algorithm code lives here.

    make -C engine
    python3 server/server.py            # then open http://127.0.0.1:8000

POST /api/run   {"docs": [{"name", "text"}...], "params": {...}, "query": {"name", "text"} | null}
                -> saves the documents to a fresh temp folder, runs engine/finder,
                   returns its JSON unchanged (or {"error": ...} with status 400/500)
GET  /api/source/<file>.c|.h   engine source, shown in the frontend's code panel
GET  /api/demo                 the documents in data/demo, for the "load demo set" button
GET  /...                      static files from web/

Python standard library only. Listens on 127.0.0.1 so it is not reachable from
other machines.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
SRC = ROOT / "engine" / "src"
DEMO = ROOT / "data" / "demo"
FINDER = next((p for p in (ROOT / "engine" / "finder", ROOT / "engine" / "finder.exe") if p.exists()), None)

MAX_DOCS = 500
MAX_DOC_BYTES = 2 * 1024 * 1024
MAX_BODY = 32 * 1024 * 1024
TIMEOUT_S = 60

# request parameter -> (engine flag, type, low, high)
PARAMS = {
    "shingle": ("--shingle", int, 1, 16),
    "hashes": ("--hashes", int, 1, 4096),
    "bands": ("--bands", int, 1, 4096),
    "rows": ("--rows", int, 1, 4096),
    "near": ("--near", float, 0.0, 1.0),
    "similar": ("--similar", float, 0.0, 1.0),
    "top": ("--top", int, 1, 1000),
}


class BadRequest(Exception):
    pass


def safe_name(name, index):
    """File name without folders or odd characters; never empty or hidden."""
    base = re.split(r"[\\/]", str(name))[-1]
    base = re.sub(r"[^\w.\- ()]+", "_", base).strip(" .")[:120]
    return base or f"document_{index + 1}.txt"


def text_of(item, what):
    if not isinstance(item, dict) or not isinstance(item.get("text"), str):
        raise BadRequest(f"{what} needs a 'text' string")
    data = item["text"].encode("utf-8")
    if len(data) > MAX_DOC_BYTES:
        raise BadRequest(f"{what} is larger than {MAX_DOC_BYTES // (1024 * 1024)} MB")
    return data


def engine_args(params):
    args = []
    for key, value in (params or {}).items():
        if key not in PARAMS:
            raise BadRequest(f"unknown parameter '{key}'")
        flag, kind, lo, hi = PARAMS[key]
        try:
            v = kind(value)
        except (TypeError, ValueError):
            raise BadRequest(f"parameter '{key}' must be a number")
        if not lo <= v <= hi:
            raise BadRequest(f"parameter '{key}' must be between {lo} and {hi}")
        args += [flag, str(v)]
    return args


def run_engine(body):
    if FINDER is None:
        raise RuntimeError("engine/finder is not built: run `make -C engine`")
    docs = body.get("docs")
    if not isinstance(docs, list) or not 2 <= len(docs) <= MAX_DOCS:
        raise BadRequest(f"send between 2 and {MAX_DOCS} documents")
    args = engine_args(body.get("params"))

    work = Path(tempfile.mkdtemp(prefix="finder-"))
    try:
        files = []
        for i, item in enumerate(docs):
            data = text_of(item, f"document {i + 1}")
            # one folder per document keeps upload order and allows repeated names
            folder = work / f"{i:04d}"
            folder.mkdir()
            path = folder / safe_name(item.get("name"), i)
            path.write_bytes(data)
            files.append(str(path))
        query = body.get("query")
        if query:
            qdir = work / "query"
            qdir.mkdir()
            qpath = qdir / safe_name(query.get("name") or "query.txt", 0)
            qpath.write_bytes(text_of(query, "query"))
            args += ["--query", str(qpath)]

        proc = subprocess.run([str(FINDER), *args, *files], capture_output=True, timeout=TIMEOUT_S)
        if proc.returncode != 0:
            msg = proc.stderr.decode("utf-8", "replace").strip().splitlines()
            raise BadRequest(next((m[7:] for m in msg if m.startswith("error: ")), "engine failed"))
        return proc.stdout
    except subprocess.TimeoutExpired:
        raise BadRequest(f"engine took longer than {TIMEOUT_S} s")
    finally:
        shutil.rmtree(work, ignore_errors=True)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(WEB), **kw)

    def send_json(self, status, payload):
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        m = re.fullmatch(r"/api/source/([a-z_]+\.[ch])", self.path)
        if m:
            path = SRC / m.group(1)
            if not path.is_file():
                return self.send_json(HTTPStatus.NOT_FOUND, {"error": "no such source file"})
            data = path.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if self.path == "/api/demo":
            docs = [{"name": p.name, "text": p.read_text(encoding="utf-8", errors="replace")}
                    for p in sorted(DEMO.glob("*.txt"))]
            return self.send_json(HTTPStatus.OK, {"docs": docs})
        if self.path.startswith("/api/"):
            return self.send_json(HTTPStatus.NOT_FOUND, {"error": "unknown endpoint"})
        super().do_GET()

    def do_POST(self):
        if self.path != "/api/run":
            return self.send_json(HTTPStatus.NOT_FOUND, {"error": "unknown endpoint"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if not 0 < length <= MAX_BODY:
                raise BadRequest("request body missing or too large")
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise BadRequest("request body must be a JSON object")
            self.send_json(HTTPStatus.OK, run_engine(body))
        except (BadRequest, json.JSONDecodeError, UnicodeDecodeError) as e:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(e)})
        except Exception as e:  # noqa: BLE001 - report, keep serving
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(e)})

    def log_message(self, fmt, *args):
        if os.environ.get("FINDER_LOG"):
            super().log_message(fmt, *args)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    if FINDER is None:
        print("warning: engine/finder not built yet - run `make -C engine`", file=sys.stderr)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"near-duplicate finder: http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
