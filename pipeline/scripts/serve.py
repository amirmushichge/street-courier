"""Serve the game without browser caching: python serve.py [port] [folder]  (folder: game by default, site for the built site)"""
import http.server, sys
ROOT = "D:/40_AI/LTX/sprite-game/" + (sys.argv[2] if len(sys.argv) > 2 else "game")
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def end_headers(self):
        self.send_header("Cache-Control", "no-store"); super().end_headers()
class S(http.server.ThreadingHTTPServer):
    request_queue_size = 128          # the game asks for about 60 files at once
S(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8741), H).serve_forever()
