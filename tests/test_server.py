import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.parse import quote
from urllib.request import urlopen

import server


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _get_json(self, path):
        with urlopen(f"http://127.0.0.1:{self.port}{path}") as resp:
            self.assertEqual(resp.status, 200)
            return json.loads(resp.read().decode("utf-8"))

    def test_graph_endpoint(self):
        data = self._get_json("/graph")
        self.assertEqual(len(data["districts"]), 31)
        self.assertEqual(len(data["divisions"]), 4)
        self.assertEqual(len(data["coastal"]), 3)
        self.assertTrue(len(data["borders"]) >= 50)

    def test_query_endpoint_success_and_highlights(self):
        q = quote("adjacent(hassan, X), coastal_district(X)")
        data = self._get_json(f"/query?q={q}")
        self.assertEqual(data["answers"], ["X = dakshina_kannada"])
        self.assertIn("dakshina_kannada", data["highlights"]["answer_districts"])
        self.assertEqual(data["proof_tree"]["status"], "success")

    def test_query_endpoint_route_and_error(self):
        q = quote("route(udupi, hassan, P)")
        data = self._get_json(f"/query?q={q}")
        self.assertTrue(len(data["highlights"]["routes"]) >= 1)

        bad = self._get_json(f"/query?q={quote('adjacent(goa, X)')}")
        self.assertIn("error", bad)

    def test_index_html_and_static_assets_served(self):
        with urlopen(f"http://127.0.0.1:{self.port}/") as resp:
            self.assertEqual(resp.status, 200)
            html = resp.read().decode("utf-8")
            self.assertIn("Karnataka", html)
        with urlopen(f"http://127.0.0.1:{self.port}/styles.css") as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn(".heritage-ribbon", resp.read().decode("utf-8"))
        with urlopen(f"http://127.0.0.1:{self.port}/app.js") as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("RULE_TEMPLATES", resp.read().decode("utf-8"))
        geo = self._get_json("/karnataka_districts.json")
        self.assertEqual(len(geo["districts"]), 31)
        self.assertIn("OpenStreetMap", geo["source"])
        with urlopen(f"http://127.0.0.1:{self.port}/favicon.ico") as resp:
            self.assertEqual(resp.status, 204)


if __name__ == "__main__":
    unittest.main()
