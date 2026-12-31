import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

from mathq.api import Handler
from mathq.build import BuildError, find_lualatex

try:
    find_lualatex()
    HAS_TEX = True
except BuildError:
    HAS_TEX = False

TYPE = "calc.j1.linear_eq.one_step"


class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        handler = type("Quiet", (Handler,), {"output": Path(cls.folder.name), "log_message": lambda *a: None})
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.folder.cleanup()

    def call(self, method, path, body=None, content_type="application/json"):
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=200)
        connection.request(method, path, body, {"Content-Type": content_type})
        response = connection.getresponse()
        data = response.read()
        connection.close()
        return response.status, data

    def test_types(self):
        status, data = self.call("GET", "/types")
        self.assertEqual((status, len(json.loads(data)["types"])), (200, 24))

    def test_errors(self):
        self.assertEqual(self.call("POST", "/sheets", b"{")[0], 400)
        self.assertEqual(self.call("POST", "/sheets", b"{}")[0], 400)
        self.assertEqual(self.call("POST", "/sheets", b"{}", "text/plain")[0], 415)
        self.assertEqual(self.call("GET", "/files/../README.md")[0], 404)

    @unittest.skipUnless(HAS_TEX, "lualatex がない")
    def test_makes_two_pdfs(self):
        status, data = self.call("POST", "/sheets", json.dumps({"types": [TYPE], "count": 4, "seed": 1}))
        self.assertEqual(status, 200, data.decode())
        for name in ("problems_pdf", "answers_pdf"):
            status, pdf = self.call("GET", json.loads(data)[name])
            self.assertEqual((status, pdf[:5]), (200, b"%PDF-"))
