import copy
import json

import pytest

from firmmatch.names import split_legal_form, standardise
from firmmatch.transform import transform

GOOD = {
    "id": "R7RX8ER1V4666J8D1I38",
    "attributes": {
        "entity": {
            "legalName": {"name": "ICICI  Bank Ltd."},
            "legalAddress": {
                "addressLines": ["ICICI Bank Tower"],
                "city": "Vadodara", "postalCode": "390007", "country": "IN",
            },
            "status": "ACTIVE",
        },
        "registration": {"lastUpdateDate": "2026-01-01T00:00:00Z"},
    },
}


@pytest.mark.parametrize("messy, expected", [
    ("tata motors ltd", "TATA MOTORS LIMITED"),
    ("Tata Motors Pvt.Ltd.", "TATA MOTORS PRIVATE LIMITED"),
    ("M/s. Tata Motors (P) Ltd.", "TATA MOTORS PRIVATE LIMITED"),
    ("Dr. Reddy's Laboratories", "DR REDDYS LABORATORIES"),
    ("Larsen & Toubro", "LARSEN AND TOUBRO"),
    ("Shah Gems L.L.P.", "SHAH GEMS LLP"),
    ("  K.P.R.  Mill   Limited ", "KPR MILL LIMITED"),
    ("S K Exports", "SK EXPORTS"),
    ("S.K. Exports", "SK EXPORTS"),
    ("Shah Gems Limited Liability Partnership", "SHAH GEMS LLP"),
    ("Société Générale", "SOCIETE GENERALE"),
    ("???", ""),
])
def test_standardise(messy, expected):
    assert standardise(messy) == expected


def test_split_legal_form():
    assert split_legal_form("TATA MOTORS PRIVATE LIMITED") == ("TATA MOTORS", "PRIVATE LIMITED")
    assert split_legal_form("ANAND EXPORTS") == ("ANAND EXPORTS", "")


def run(tmp_path, *records):
    raw = tmp_path / "raw.jsonl"
    raw.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")
    counts = transform(raw, tmp_path / "clean.jsonl", tmp_path / "rejects.jsonl")
    read = lambda name: [json.loads(x) for x in (tmp_path / name).read_text("utf-8").splitlines()]
    return counts, read("clean.jsonl"), read("rejects.jsonl")


def test_good_record_is_cleaned(tmp_path):
    counts, [company], _ = run(tmp_path, GOOD)
    assert counts == (1, 0)
    assert company["name"] == "ICICI Bank Ltd."
    assert company["core_name"] == "ICICI BANK"
    assert company["address"] == "ICICI Bank Tower, Vadodara, 390007, IN"


def test_bad_records_are_rejected_with_a_reason(tmp_path):
    typo, no_status, broken = (copy.deepcopy(GOOD) for _ in range(3))
    typo["id"] = "R7RX8ER1V4666J8D1I39"
    no_status["attributes"]["entity"]["status"] = "NULL"
    del broken["attributes"]["registration"]
    counts, _, rejects = run(tmp_path, typo, no_status, broken)
    assert counts == (0, 3)
    assert "check digits" in rejects[0]["reason"]
    assert rejects[1]["reason"].startswith("status:")
    assert "registration" in rejects[2]["reason"]
