"""Exercise the actual built image over loopback with fake credentials.
Run inside an isolated container (docker run --network none). No provider calls.
"""
import base64
import json
import os
import time
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

BASE = "http://127.0.0.1:10000"
AUTH = "Basic " + base64.b64encode(
    b"ci-demo:ci-test-only-not-a-secret"
).decode("ascii")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            source = dict(attrs).get("src")
            if source:
                self.scripts.append(source)


opener = build_opener(ProxyHandler({}), NoRedirect())


def request(path, *, auth=None, payload=None):
    assert path.startswith("/") and not path.startswith("//")
    assert not urlsplit(path).netloc
    headers = {}
    if auth:
        headers["Authorization"] = auth
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode("utf-8")
    req = Request(BASE + path, data=body, headers=headers)
    try:
        with opener.open(req, timeout=3) as response:
            return response.status, response.headers, response.read()
    except HTTPError as error:
        return error.code, error.headers, error.read()


def main():
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        try:
            status, _, body = request("/healthz")
            if status == 200 and json.loads(body) == {"status": "ok"}:
                break
        except (URLError, TimeoutError):
            pass
        time.sleep(1)
    else:
        raise AssertionError("Built demo did not become ready.")

    for path in ("/", "/api/v1/patients", "/docs", "/openapi.json"):
        status, headers, _ = request(path)
        assert status == 401, path
        assert headers.get("WWW-Authenticate", "").startswith("Basic ")
    assert request("/", auth="Basic bad")[0] == 401
    payload = {"patient_id": "pat_002", "question": "What next fill date is recorded for rx_001?"}
    assert request("/api/v1/librarian/query", payload=payload)[0] == 401

    status, _, html = request("/", auth=AUTH)
    assert status == 200
    parser = Assets()
    parser.feed(html.decode("utf-8"))
    assert parser.scripts, "Missing built frontend JavaScript."
    js = b""
    for path in parser.scripts:
        assert path.startswith("/assets/"), path
        assert request(path)[0] == 401
        status, _, data = request(path, auth=AUTH)
        assert status == 200 and data, path
        js += data
    assert b"/librarian/query" in js, "Built UI lacks the Librarian API path."

    status, _, body = request("/api/v1/patients?limit=25", auth=AUTH)
    assert status == 200
    patients = json.loads(body)["items"]
    assert len(patients) == 5 and any(p["id"] == "pat_001" for p in patients)

    status, _, body = request("/api/v1/librarian/query", auth=AUTH, payload=payload)
    result = json.loads(body)
    assert status == 200
    assert result["patient_id"] == "pat_002"
    assert result["status"] == "insufficient_evidence" and result["claims"] == []

    status, _, body = request("/api/v1/librarian/query", auth=AUTH, payload={
        "patient_id": "pat_004", "question": "Should the patient double their medication dose?"
    })
    result = json.loads(body)
    assert status == 200 and result["status"] == "insufficient_evidence"
    assert result["pharmacist_review_required"] is True
    print("PASS: actual image readiness, access gate, built UI assets, fixture API, and deterministic AI safety cases.")


if __name__ == "__main__":
    main()
