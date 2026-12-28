import json

import pytest
from pymongo.errors import DuplicateKeyError

from firmmatch.load import load


def write(path, *companies):
    path.write_text("\n".join(json.dumps(c) for c in companies))
    return path


def test_running_twice_creates_no_duplicates(tmp_path, companies):
    file = write(tmp_path / "c.jsonl", {"lei": "A", "name": "One"}, {"lei": "B", "name": "Two"})
    assert load(file, companies) == {"inserted": 2, "changed": 0, "unchanged": 0}
    assert load(file, companies) == {"inserted": 0, "changed": 0, "unchanged": 2}
    assert companies.count_documents({}) == 2


def test_changed_company_is_updated_in_place(tmp_path, companies):
    load(write(tmp_path / "c.jsonl", {"lei": "A", "name": "Old"}), companies)
    load(write(tmp_path / "c.jsonl", {"lei": "A", "name": "New"}), companies)
    assert [c["name"] for c in companies.find()] == ["New"]


def test_database_itself_refuses_a_duplicate_lei(tmp_path, companies):
    load(write(tmp_path / "c.jsonl", {"lei": "A", "name": "One"}), companies)
    with pytest.raises(DuplicateKeyError):
        companies.insert_one({"lei": "A", "name": "Copy"})
