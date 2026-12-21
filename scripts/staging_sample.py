"""Sample app for staging.sh: /health is 200 only when Mongo's port answers."""
import os
import socket
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(os.environ["MONGO_URL"])
        try:
            socket.create_connection((url.hostname, url.port), timeout=2).close()
            code, body = 200, b'{"ok": true, "mongo": "reachable"}'
        except OSError:
            code, body = 503, b'{"ok": false}'
        self.send_response(code)
        self.end_headers()
        self.wfile.write(body)


HTTPServer(("127.0.0.1", int(os.environ["PORT"])), Handler).serve_forever()
