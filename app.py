"""Local-only HTTP API and single-page interface for service routing."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import joblib

from routing import prediction_payload

ROOT = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(ROOT, "model.joblib")
MAX_BODY_BYTES = 64 * 1024


class Handler(BaseHTTPRequestHandler):
    server_version = "KestrelRouter/1.0"

    def send_json(self, status, value):
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            self.send_json(200, {"status": "ok", "model_loaded": hasattr(self.server, "model_bundle")})
        elif path in {"/styles.css", "/app.js", "/favicon.svg"}:
            content_type = {
                "/styles.css": "text/css; charset=utf-8",
                "/app.js": "text/javascript; charset=utf-8",
                "/favicon.svg": "image/svg+xml",
            }[path]
            try:
                with open(os.path.join(ROOT, path.lstrip("/")), "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)
            except OSError:
                self.send_json(404, {"error": "Asset not found."})
        elif path == "/":
            try:
                with open(os.path.join(ROOT, "index.html"), "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except OSError:
                self.send_json(500, {"error": "The local screen could not be loaded."})
        else:
            self.send_json(404, {"error": "Page not found."})

    def do_POST(self):
        if urlparse(self.path).path != "/api/predict":
            self.send_json(404, {"error": "Endpoint not found."})
            return
        if not hasattr(self.server, "model_bundle"):
            self.send_json(503, {"error": "The local model is not ready. Run the training step in README first."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(400, {"error": "Invalid request length."})
            return
        if length <= 0 or length > MAX_BODY_BYTES:
            self.send_json(413 if length > MAX_BODY_BYTES else 400,
                           {"error": "Request body must be between 1 byte and 64 KB."})
            return
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            bundle = self.server.model_bundle
            result = prediction_payload(bundle["model"], body, bundle["review_margin"])
            self.send_json(200, result)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json(400, {"error": "Send a valid UTF-8 JSON object."})
        except ValueError as exc:
            self.send_json(400, {"error": str(exc)})
        except Exception:
            # Avoid returning file paths, stack traces, or customer data to the browser.
            self.send_json(500, {"error": "Prediction could not be completed. Please check the request and try again."})

    def log_message(self, fmt, *args):
        # Keep logs free of full request bodies and customer text.
        print("%s - %s" % (self.address_string(), fmt % args))


def serve(host="127.0.0.1", port=8000):
    server = ThreadingHTTPServer((host, port), Handler)
    if os.path.exists(MODEL_PATH):
        try:
            server.model_bundle = joblib.load(MODEL_PATH)
        except Exception as exc:
            raise RuntimeError("Could not load model.joblib. Rebuild it with train_model.py.") from exc
    print("Kestrel Router listening on http://%s:%s" % (host, port))
    if not hasattr(server, "model_bundle"):
        print("Model is not built yet; stop and run the training step in README.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping local service.")
    finally:
        server.server_close()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Run the local-only Kestrel routing service")
    parser.add_argument("--host", default="127.0.0.1", help="Defaults to loopback for local-only access")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    serve(args.host, args.port)
