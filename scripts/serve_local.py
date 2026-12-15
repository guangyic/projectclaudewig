"""Serve web/ locally the way Vercel does: static files from web/public, POST /api/compose to the function."""
import http.server
import importlib.util
import json
import sys
from pathlib import Path
WEB = Path(__file__).resolve().parent.parent / "web"
spec = importlib.util.spec_from_file_location("compose_api", WEB / "api/compose.py")
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(WEB / "public"), **k)

    def do_POST(self):
        if self.path.startswith("/api/compose"):
            return api.handler.do_POST(self)
        self.send_error(404)

    def _send(self, code, body):
        return api.handler._send(self, code, body)

    def log_message(self, fmt, *args):
        if "api" in (args[0] if args else ""):
            sys.stderr.write("%s\n" % (fmt % args))


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
print(f"http://localhost:{port}", flush=True)
http.server.ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
