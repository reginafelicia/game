#!/usr/bin/env python3
"""Local dashboard for the Prompt → Animation generator.

Run:   python3 dashboard/server.py        (then open the URL it prints)
Opts:  --port 8765   --no-browser

Everything runs on your own machine: no internet, no accounts, no API keys.
Generated animations are saved in dashboard/library/ as standalone .html files.
Only Python 3.8+ standard library is used.
"""
import argparse
import importlib.util
import json
import pathlib
import re
import sys
import threading
import time
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, quote

ROOT = pathlib.Path(__file__).resolve().parent
SKILL = ROOT.parent / ".claude" / "skills" / "prompt-to-animation"
LIBRARY = ROOT / "library"
MAX_BODY = 5 * 1024 * 1024
ID_RE = re.compile(r"^[a-z0-9-]{1,80}$")


def load_module(name: str):
    path = SKILL / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BUILD_STORY = load_module("build_story")
BUILD_MOTION = load_module("build_animation")


def render(mode: str, cfg: dict) -> str:
    if mode == "story":
        return BUILD_STORY.render_html(cfg)
    if mode == "motion":
        return BUILD_MOTION.render_html(cfg)
    raise ValueError("mode must be 'story' or 'motion'")


def slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return (s or "animation")[:50]


def summarize(mode: str, cfg: dict) -> dict:
    title = cfg.get("title") or ""
    words = scenes = 0
    if mode == "story" and cfg.get("story"):
        st = cfg["story"]
        title = title or st.get("title", "")
        scenes = len(st.get("scenes", []))
        words = sum(len(l.get("text", "").split()) if isinstance(l, dict) else len(str(l).split())
                    for sc in st.get("scenes", []) for l in sc.get("lines", []))
    else:
        text = cfg.get("text", "")
        words = len(text.split())
        scenes = len([p for p in re.split(r"\n\s*\n" if mode == "story" else r"(?<=[.!?])\s+|\n+", text) if p.strip()])
    return {"title": title or "Untitled", "words": words, "scenes": scenes}


def list_library() -> list:
    items = []
    for meta in LIBRARY.glob("*.json"):
        try:
            m = json.loads(meta.read_text(encoding="utf-8"))
            if (LIBRARY / f"{m['id']}.html").exists():
                items.append(m)
        except (OSError, ValueError, KeyError):
            continue
    items.sort(key=lambda m: m.get("created", 0), reverse=True)
    return items


class Handler(BaseHTTPRequestHandler):
    server_version = "AnimationDashboard/1.0"

    # ---- helpers -------------------------------------------------------
    def log_message(self, fmt, *args):  # quieter console
        if "/api/" in (args[0] if args else ""):
            sys.stderr.write("  " + fmt % args + "\n")

    def _allowed_host(self) -> bool:
        # Protect against DNS-rebinding: only answer requests addressed to localhost.
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost", "[::1]"):
            return False
        origin = self.headers.get("Origin")
        if origin and origin != "null":
            o = urlparse(origin).hostname or ""
            if o not in ("127.0.0.1", "localhost", "::1"):
                return False
        return True

    def _send(self, code, body: bytes, ctype="application/json; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def _error(self, code, msg):
        self._json({"error": msg}, code)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            raise ValueError("request too large")
        raw = self.rfile.read(n) if n else b"{}"
        return json.loads(raw.decode("utf-8"))

    # ---- routes --------------------------------------------------------
    def do_GET(self):
        if not self._allowed_host():
            return self._error(403, "forbidden host")
        url = urlparse(self.path)
        path = url.path
        if path in ("/", "/index.html"):
            return self._send(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/api/library":
            return self._json(list_library())
        if path == "/api/example":
            ex = json.loads((SKILL / "assets" / "examples" / "clock-story.json").read_text(encoding="utf-8"))
            return self._json({"storyboard": ex})
        m = re.match(r"^/library/([a-z0-9-]+)\.html$", path)
        if m and ID_RE.match(m.group(1)):
            f = LIBRARY / f"{m.group(1)}.html"
            if not f.exists():
                return self._error(404, "not found")
            extra = {}
            if "download" in parse_qs(url.query):
                extra["Content-Disposition"] = f"attachment; filename*=UTF-8''{quote(f.name)}"
            return self._send(200, f.read_bytes(), "text/html; charset=utf-8", extra)
        return self._error(404, "not found")

    do_HEAD = do_GET

    def do_POST(self):
        if not self._allowed_host():
            return self._error(403, "forbidden host")
        path = urlparse(self.path).path
        try:
            body = self._body()
            mode, cfg = body.get("mode"), body.get("cfg") or {}
            if path == "/api/render":
                html = render(mode, cfg)
                return self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
            if path == "/api/generate":
                html = render(mode, cfg)
                info = summarize(mode, cfg)
                LIBRARY.mkdir(exist_ok=True)
                ident = f"{slugify(info['title'])}-{time.strftime('%Y%m%d-%H%M%S')}"
                k = 1
                while (LIBRARY / f"{ident}.html").exists():
                    k += 1
                    ident = f"{slugify(info['title'])}-{time.strftime('%Y%m%d-%H%M%S')}-{k}"
                (LIBRARY / f"{ident}.html").write_text(html, encoding="utf-8")
                meta = {"id": ident, "mode": mode, "created": time.time(), "size": len(html), "cfg": cfg, **info}
                (LIBRARY / f"{ident}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
                return self._json(meta, 201)
        except (ValueError, TypeError, KeyError) as e:
            return self._error(400, str(e))
        except Exception as e:  # keep the server alive, report the problem
            return self._error(500, f"{type(e).__name__}: {e}")
        return self._error(404, "not found")

    def do_DELETE(self):
        if not self._allowed_host():
            return self._error(403, "forbidden host")
        m = re.match(r"^/api/library/([a-z0-9-]+)$", urlparse(self.path).path)
        if not m or not ID_RE.match(m.group(1)):
            return self._error(404, "not found")
        removed = False
        for ext in (".html", ".json"):
            f = LIBRARY / f"{m.group(1)}{ext}"
            if f.exists():
                f.unlink()
                removed = True
        return self._json({"deleted": removed}, 200 if removed else 404)


def main() -> int:
    ap = argparse.ArgumentParser(description="Local dashboard for the Prompt → Animation generator")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true", help="Don't open a browser tab automatically")
    a = ap.parse_args()
    LIBRARY.mkdir(exist_ok=True)

    server = None
    for port in range(a.port, a.port + 20):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    if not server:
        print(f"No free port between {a.port} and {a.port + 19}.", file=sys.stderr)
        return 1
    url = f"http://localhost:{server.server_address[1]}/"
    print("\n  🎬 Prompt → Animation dashboard")
    print(f"  Open: {url}")
    print(f"  Library: {LIBRARY}")
    print("  Press Ctrl+C to stop.\n")
    if not a.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
