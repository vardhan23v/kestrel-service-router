"""Vercel serverless endpoint for one routing prediction."""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler

import joblib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from routing import prediction_payload

MODEL_PATH = os.path.join(ROOT, "model.joblib")
MAX_BODY_BYTES = 64 * 1024
try:
    MODEL_BUNDLE = joblib.load(MODEL_PATH)
    MODEL_ERROR = None
except Exception:
    MODEL_BUNDLE = None
    MODEL_ERROR = "The model is not available. Contact the site owner."


class handler(BaseHTTPRequestHandler):
    def _json(self, status, value):
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if MODEL_BUNDLE is None:
            self._json(503, {"error": MODEL_ERROR})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._json(400, {"error": "Invalid request length."})
            return
        if length <= 0 or length > MAX_BODY_BYTES:
            self._json(413 if length > MAX_BODY_BYTES else 400,
                       {"error": "Request body must be between 1 byte and 64 KB."})
            return
        try:
            record = json.loads(self.rfile.read(length).decode("utf-8"))
            result = prediction_payload(MODEL_BUNDLE["model"], record, MODEL_BUNDLE["review_margin"])
            self._json(200, result)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._json(400, {"error": "Send a valid UTF-8 JSON object."})
        except ValueError as exc:
            self._json(400, {"error": str(exc)})
        except Exception:
            self._json(500, {"error": "Prediction could not be completed. Please try again."})

    def log_message(self, fmt, *args):
        # Never log customer message bodies.
        print("%s - %s" % (self.address_string(), fmt % args))
