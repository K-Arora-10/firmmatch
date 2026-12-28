"""Extraction is tested against a small fake GLEIF server, never the real one."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import pytest
import requests

from firmmatch.extract import extract, fetch_records, make_session


@pytest.fixture
def fake_gleif():
    state = {"calls": [], "failures": []}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            page = int(parse_qs(urlparse(self.path).query)["page[number]"][0])
            state["calls"].append(page)
            status = state["failures"].pop(0) if state["failures"] else 200
            body = {
                "meta": {"pagination": {"lastPage": 3}},
                "data": [{"id": f"p{page}-{i}"} for i in range(2)],
            }
            self.send_response(status)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    state["url"] = f"http://127.0.0.1:{server.server_port}/"
    yield state
    server.shutdown()


def test_follows_every_page(fake_gleif):
    records = list(fetch_records(url=fake_gleif["url"]))
    assert [r["id"] for r in records] == ["p1-0", "p1-1", "p2-0", "p2-1", "p3-0", "p3-1"]


def test_stops_at_the_limit(fake_gleif):
    assert len(list(fetch_records(limit=3, url=fake_gleif["url"]))) == 3
    assert sorted(fake_gleif["calls"]) == [1, 2]


def test_retries_when_the_server_struggles(fake_gleif):
    fake_gleif["failures"] = [503, 429]
    records = list(fetch_records(limit=2, url=fake_gleif["url"], session=make_session(0)))
    assert len(records) == 2
    assert fake_gleif["calls"] == [1, 1, 1]


def test_failed_run_keeps_the_previous_file(fake_gleif, tmp_path):
    out = tmp_path / "raw.jsonl"
    out.write_text("yesterday's data")
    fake_gleif["failures"] = [400]
    with pytest.raises(requests.HTTPError):
        extract(out, url=fake_gleif["url"])
    assert out.read_text() == "yesterday's data"
