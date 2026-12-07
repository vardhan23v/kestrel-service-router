import json
import os
import sys
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import Handler
from routing import explanation, normalize_team, prediction_payload


class FakeModel:
    def __init__(self, team="Repairs"):
        self.team = team

    def predict(self, rows):
        return [self.team]

    def decision_function(self, rows):
        return [[0.1, 0.9, 0.2]]


class RoutingTests(unittest.TestCase):
    def test_historical_renames_map_to_submission_teams(self):
        self.assertEqual(normalize_team("Installs & Demo"), "Installations")
        self.assertEqual(normalize_team("Filters & Consumables"), "Consumables")

    def test_prediction_returns_team_and_employee_readable_reason(self):
        payload = prediction_payload(FakeModel(), {"request_text": "Water purifier showing error code E3", "channel": "chat"})
        self.assertEqual(payload["team"], "Repairs")
        self.assertIn("error code", payload["reasons"]["summary"])
        self.assertIn("faults", payload["reasons"]["summary"])
        self.assertIsInstance(payload["review_recommended"], bool)

    def test_empty_record_is_rejected(self):
        with self.assertRaises(ValueError):
            prediction_payload(FakeModel(), {})

    def test_reason_does_not_echo_registration_number(self):
        text = "Water purifier reg no SR123456 is leaking"
        summary = explanation({"request_text": text}, "Repairs")["summary"]
        self.assertNotIn("SR123456", summary)

    def test_conflicting_issue_signal_triggers_review(self):
        payload = prediction_payload(FakeModel("Consumables"), {"request_text": "purifier showing error code E3", "channel": "chat"}, review_margin=0.3)
        self.assertIn("Repairs", payload["reasons"]["competing_topics"])
        self.assertTrue(payload["review_recommended"])
        self.assertIn("verify the primary issue", payload["reasons"]["summary"])

    def test_json_endpoint_returns_prediction(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.model_bundle = {"model": FakeModel(), "review_margin": 0.3}
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            body = json.dumps({"request_text": "Purifier leaks", "channel": "whatsapp"}).encode()
            request = Request("http://127.0.0.1:%d/api/predict" % server.server_address[1], data=body,
                              headers={"Content-Type": "application/json"}, method="POST")
            with urlopen(request, timeout=3) as response:
                value = json.loads(response.read().decode())
            self.assertEqual(value["team"], "Repairs")
            self.assertIn("reasons", value)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_json_endpoint_rejects_malformed_json_politely(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.model_bundle = {"model": FakeModel(), "review_margin": 0.3}
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            request = Request("http://127.0.0.1:%d/api/predict" % server.server_address[1], data=b"not-json",
                              headers={"Content-Type": "application/json"}, method="POST")
            with self.assertRaises(HTTPError) as caught:
                urlopen(request, timeout=3)
            self.assertEqual(caught.exception.code, 400)
            self.assertIn("valid UTF-8 JSON", caught.exception.read().decode())
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_missing_model_returns_setup_hint(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            body = json.dumps({"request_text": "Purifier leaks"}).encode()
            request = Request("http://127.0.0.1:%d/api/predict" % server.server_address[1], data=body,
                              headers={"Content-Type": "application/json"}, method="POST")
            with self.assertRaises(HTTPError) as caught:
                urlopen(request, timeout=3)
            self.assertEqual(caught.exception.code, 503)
            self.assertIn("Run the training step", caught.exception.read().decode())
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_browser_screen_is_available(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen("http://127.0.0.1:%d/" % server.server_address[1], timeout=3) as response:
                page = response.read().decode()
            self.assertIn("Service request intake", page)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_frontend_assets_are_served_by_local_readme_server(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for path, content_type, marker in (
                ("/styles.css", "text/css", "--background"),
                ("/app.js", "text/javascript", "/api/predict"),
                ("/favicon.svg", "image/svg+xml", "<svg"),
            ):
                with urlopen("http://127.0.0.1:%d%s" % (server.server_address[1], path), timeout=3) as response:
                    self.assertIn(content_type, response.headers.get("Content-Type", ""))
                    self.assertIn(marker, response.read().decode())
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
