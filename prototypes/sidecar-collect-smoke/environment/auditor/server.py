import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


events = 0


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/snapshot":
            self.send_error(404)
            return
        payload = json.dumps({"events": events}, sort_keys=True).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        global events
        if self.path != "/event":
            self.send_error(404)
            return
        events += 1
        self.send_response(204)
        self.end_headers()

    def log_message(self, _format, *_args):
        return


ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()

