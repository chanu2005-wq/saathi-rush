"""ScreenSaathi development server.

Serves files from the client/ directory only, using Python's standard
library (http.server). No framework, database, login, or API.

Blocks path traversal, returns 404 for unknown files, listens on
127.0.0.1:8000 by default, and honors the PORT environment variable.
"""

import http.server
import os
import posixpath
import socket
import socketserver
import urllib.parse

HOST = "127.0.0.1"
PORT = int(os.environ.get("PORT", "8000"))

# Resolve the client/ directory relative to this file so the server works
# regardless of the current working directory.
_HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT_DIR = os.path.normpath(os.path.join(_HERE, os.pardir, "client"))


class _Handler(http.server.SimpleHTTPRequestHandler):
    """Request handler that serves only client/ and blocks traversal."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=CLIENT_DIR, **kwargs)

    def translate_path(self, path):
        """Force all paths under client/ and reject traversal."""
        # Drop the query string before resolving the path.
        path = urllib.parse.urlparse(path).path
        path = urllib.parse.unquote(path)
        path = posixpath.normpath(path)
        # Strip leading slash and any leading dots / traversal segments.
        rel = path.lstrip("/")
        if rel.startswith("..") or rel == "" or rel == ".":
            rel = "index.html"
        # Reject any remaining traversal attempts.
        if ".." in rel.split("/"):
            self.send_error(404, "Not found")
            return ""
        return os.path.join(CLIENT_DIR, rel)

    def end_headers(self):
        # Cache assets briefly; never cache the page itself.
        if self.path.endswith((".css", ".py", ".js")):
            self.send_header("Cache-Control", "public, max-age=3600")
        super().end_headers()

    def log_message(self, fmt, *args):  # pragma: no cover - dev logging only
        print("%s - - [%s] %s" % (self.address_string(), self.log_date_time_string(), fmt % args))


class _ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


def main():
    os.chdir(CLIENT_DIR)
    with _ReusableTCPServer((HOST, PORT), _Handler) as httpd:
        print("ScreenSaathi server: http://{}:{} (serving {})".format(HOST, PORT, CLIENT_DIR))
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down.")
            httpd.server_close()


if __name__ == "__main__":
    main()
