"""Database tests use the real MongoDB from Docker Compose, in a throwaway database."""
import uuid

import pytest

from firmmatch.load import get_collection


@pytest.fixture
def companies(monkeypatch):
    name = f"firmmatch_test_{uuid.uuid4().hex[:8]}"
    monkeypatch.setenv("MONGO_DB", name)
    collection = get_collection()
    yield collection
    collection.database.client.drop_database(name)
