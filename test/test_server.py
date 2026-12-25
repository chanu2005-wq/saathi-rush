"""Integration tests for the ScreenSaathi development server (server/server.py).

Tests that the home page loads, unknown files return 404, and path
traversal attempts are blocked. Uses only the standard library.
"""

import os
import sys
import threading
import unittest
import http.server
import socketserver
from urllib.request import urlopen, Request
from urllib.error import HTTPError

# Make server/ importable.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), os.pardir, "server"))

from server import CLIENT_DIR, _Handler, PORT  # noqa: E402


class _QuietTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


def _find_free_port():
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class ServerTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.port = _find_free_port()
        cls.httpd = _QuietTCPServer(("127.0.0.1", cls.port), _Handler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _get(self, path):
        return urlopen("http://127.0.0.1:{}{}".format(self.port, path), timeout=5)

    def test_home_page_loads(self):
        resp = self._get("/")
        self.assertEqual(resp.status, 200)
        body = resp.read().decode("utf-8")
        self.assertIn("ScreenSaathi", body)
        self.assertIn("Demo data only", body)

    def test_missing_file_returns_404(self):
        with self.assertRaises(HTTPError) as ctx:
            self._get("/does-not-exist.html")
        self.assertEqual(ctx.exception.code, 404)

    def test_path_traversal_is_blocked(self):
        # Attempt to read a file outside client/.
        with self.assertRaises(HTTPError) as ctx:
            self._get("/../../../etc/passwd")
        self.assertEqual(ctx.exception.code, 404)

    def test_client_files_serve_with_correct_content_type(self):
        resp = self._get("/style.css")
        self.assertEqual(resp.status, 200)
        self.assertIn("text/css", resp.headers.get("Content-Type", ""))

    def test_core_py_serves(self):
        resp = self._get("/core.py")
        self.assertEqual(resp.status, 200)
        body = resp.read().decode("utf-8")
        self.assertIn("def fresh", body)


if __name__ == '__main__':
    unittest.main()
