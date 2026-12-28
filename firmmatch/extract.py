"""Step 1: download Indian company records from the public GLEIF API."""
import itertools
import json
import logging
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

log = logging.getLogger(__name__)

API_URL = "https://api.gleif.org/api/v1/lei-records"
PAGE_SIZE = 200  # GLEIF's maximum
MAX_RECORDS = 10_000  # GLEIF refuses page-based requests beyond this
WORKERS = 4  # quick enough without hammering a free public API
TIMEOUT = (5, 60)  # seconds to connect, seconds to wait for a reply


def make_session(backoff: float = 1.0) -> requests.Session:
    """A session that retries dropped connections, rate limits and server errors."""
    retry = Retry(
        total=5,
        backoff_factor=backoff,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    session = requests.Session()
    for scheme in ("https://", "http://"):
        session.mount(scheme, HTTPAdapter(max_retries=retry))
    return session


def fetch_records(limit: int = MAX_RECORDS, session=None, url: str = API_URL):
    """Yield raw GLEIF records in page order until we hit the limit or run out."""
    limit = min(limit, MAX_RECORDS)
    session = session or make_session()

    def get_page(number: int) -> dict:
        params = {
            "filter[entity.legalAddress.country]": "IN",
            "filter[entity.category]": "GENERAL",  # companies, not funds or sole traders
            # Oldest registrations first, so a re-run asks for the same companies.
            "sort": "registration.initialRegistrationDate",
            "page[size]": PAGE_SIZE,
            "page[number]": number,
        }
        response = session.get(url, params=params, timeout=TIMEOUT)
        response.raise_for_status()
        log.info("page %s fetched", number)
        return response.json()

    # Page 1 tells us how many pages there are; the rest can then run in parallel.
    first = get_page(1)
    per_page = max(len(first["data"]), 1)
    last_page = min(first["meta"]["pagination"]["lastPage"], math.ceil(limit / per_page))
    pool = ThreadPoolExecutor(WORKERS)
    try:
        pages = itertools.chain([first], pool.map(get_page, range(2, last_page + 1)))
        records = itertools.chain.from_iterable(page["data"] for page in pages)
        yield from itertools.islice(records, limit)
    finally:
        pool.shutdown(cancel_futures=True)


def extract(out_path: Path, limit: int = MAX_RECORDS, **kwargs) -> int:
    """Save raw records as JSON lines. A failed run never replaces a good file."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    partial = out_path.with_suffix(".partial")
    count = 0
    with partial.open("w", encoding="utf-8") as f:
        for record in fetch_records(limit, **kwargs):
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            count += 1
    partial.replace(out_path)
    return count
