import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest


class DemoAPIHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            status = 200
            payload = {"status": "ok"}
        else:
            status = 404
            payload = {"error": "not_found"}

        body = json.dumps(payload).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


@pytest.fixture(scope="module")
def api_url():
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        DemoAPIHandler,
    )

    thread = threading.Thread(
        target=server.serve_forever,
        daemon=True,
    )
    thread.start()

    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_health_endpoint_returns_200(api_url):
    with urlopen(f"{api_url}/health", timeout=5) as response:
        body = json.load(response)

        assert response.status == 200
        assert body == {"status": "ok"}
        assert response.headers["Content-Type"] == "application/json"


def test_unknown_endpoint_returns_404(api_url):
    with pytest.raises(HTTPError) as error:
        urlopen(f"{api_url}/missing", timeout=5)

    response = error.value

    try:
        assert response.code == 404
        assert json.load(response) == {"error": "not_found"}
    finally:
        response.close()