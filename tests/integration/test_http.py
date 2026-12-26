"""Black-box checks of the real Linux loopback host; start daycompass first."""
import http.client
import os
from pathlib import Path
import unittest
from urllib.parse import urlsplit

URL = urlsplit(os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/"))
ROOT = Path(__file__).resolve().parents[2]

class HostContract(unittest.TestCase):
    def request(self, method, path, headers=None):
        conn = http.client.HTTPConnection(URL.hostname, URL.port or 80, timeout=5)
        try:
            conn.request(method, path, headers=headers or {})
            response = conn.getresponse()
            return response.status, dict((k.lower(), v) for k,v in response.getheaders()), response.read()
        finally:
            conn.close()

    def test_embedded_page_and_headers(self):
        status, headers, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(body, (ROOT / "web/index.html").read_bytes())
        self.assertEqual(headers.get("cache-control"), "no-store")
        self.assertEqual(headers.get("x-frame-options"), "DENY")
        self.assertEqual(headers.get("referrer-policy"), "no-referrer")

    def test_voice_assets(self):
        for asset in ("nova-samples.json", "nova-engine.bin", "nova-licenses.txt"):
            status, _, body = self.request("GET", "/" + asset)
            self.assertEqual(status, 200)
            self.assertEqual(body, (ROOT / "web" / asset).read_bytes())
        self.assertEqual(self.request("GET", "/voice/kitten-nano-08.bin")[0], 404)

    def test_health(self):
        status, headers, body = self.request("GET", "/alive")
        self.assertEqual(status, 204)
        self.assertEqual(headers.get("x-daycompass"), "1")
        self.assertEqual(body, b"")

    def test_rejects_other_hosts(self):
        self.assertEqual(self.request("GET", "/", {"Host":"example.invalid"})[0], 403)

    def test_rejects_non_get(self):
        self.assertEqual(self.request("POST", "/")[0], 403)

    def test_unknown_route(self):
        self.assertEqual(self.request("GET", "/missing")[0], 404)

if __name__ == "__main__":
    unittest.main(verbosity=2)
