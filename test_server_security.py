"""No-network security checks for the production server.

Run: python -m unittest -v test_server_security.py
"""
import base64
import http.client
import os
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from server import Handler


class SecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def get(self, path, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=5)
        conn.request('GET', path, headers=headers or {})
        response = conn.getresponse()
        status, content = response.status, response.read()
        conn.close()
        return status, content

    def test_healthy_without_login(self):
        status, body = self.get('/healthz')
        self.assertEqual(status, 200)
        self.assertIn(b'ok', body)

    @patch.dict(os.environ, {'DASHBOARD_USER': 'owner', 'DASHBOARD_PASSWORD': 'a' * 24})
    def test_unauthorized_endpoints(self):
        for path in ('/', '/graph', '/trait-catalog', '/storage-status'):
            with self.subTest(path=path):
                self.assertEqual(self.get(path)[0], 401)

    @patch.dict(os.environ, {'DASHBOARD_USER': 'owner', 'DASHBOARD_PASSWORD': 'a' * 24})
    def test_invalid_credentials(self):
        token = base64.b64encode(b'owner:wrong').decode()
        self.assertEqual(self.get('/graph', {'Authorization': 'Basic ' + token})[0], 401)

    @patch.dict(os.environ, {'DASHBOARD_USER': 'owner', 'DASHBOARD_PASSWORD': ''})
    def test_missing_password_fails_closed(self):
        self.assertEqual(self.get('/')[0], 503)

    @patch.dict(os.environ, {'DASHBOARD_USER': 'owner', 'DASHBOARD_PASSWORD': 'a' * 24})
    def test_html_authenticated(self):
        token = base64.b64encode(('owner:' + 'a' * 24).encode()).decode()
        status, body = self.get('/', {'Authorization': 'Basic ' + token})
        self.assertEqual(status, 200)
        self.assertIn(b'STROYKIT Audience Graph', body)


if __name__ == '__main__':
    unittest.main()
