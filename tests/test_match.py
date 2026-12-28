import pytest
from fastapi.testclient import TestClient

from firmmatch.api import app
from firmmatch.match import Matcher, match_names
from firmmatch.names import split_legal_form, standardise


def company(lei, name, status="ACTIVE"):
    core, form = split_legal_form(standardise(name))
    return {
        "lei": lei, "name": name, "standard_name": standardise(name), "core_name": core,
        "legal_form": form, "address": "Somewhere, IN", "status": status,
    }


COMPANIES = [
    company("L1", "TATA MOTORS LIMITED"),
    company("L2", "TATA MOTORS FINANCE LIMITED"),
    company("L3", "L&T FINANCE LIMITED", "INACTIVE"),
    company("L4", "L&T FINANCE LIMITED"),
    company("L5", "ANAND EXPORTS"),
    company("L6", "ANAND EXPORTS"),
    company("L7", "KHARAR TOLLWAY 1 PRIVATE LIMITED"),
]


def ask(*names):
    return match_names(list(names), Matcher(COMPANIES))


@pytest.mark.parametrize("messy, lei", [
    ("tata motors ltd.", "L1"),
    ("M/s Tata Moters Ltd", "L1"),
    ("Motors Tata", "L1"),
    ("L & T Finance", "L4"),  # the active one of two records
])
def test_clear_matches(messy, lei):
    [result] = ask(messy)
    assert (result["result"], result["lei"]) == ("matched", lei)


@pytest.mark.parametrize("messy, reason", [
    ("Tata Motor Finances Co", "weak match"),
    ("Anand Exports", "more than one company fits"),
    ("Kharar Tollway 2 Pvt Ltd", "numbers in the name differ"),
])
def test_doubtful_names_go_to_review(messy, reason):
    [result] = ask(messy)
    assert (result["result"], result["reason"]) == ("needs_review", reason)
    assert "official_name" not in result  # we list candidates, we don't pick one
    assert result["candidates"]


def test_unknown_and_unreadable_names_have_no_match():
    assert [r["result"] for r in ask("Zebra Umbrella Works", "???")] == ["no_match"] * 2


def test_duplicate_inputs_are_merged():
    [result] = ask("Tata Motors Ltd", "TATA MOTORS LIMITED", "tata moters")
    assert result["inputs"] == ["Tata Motors Ltd", "TATA MOTORS LIMITED", "tata moters"]


def post(content):
    return TestClient(app).post("/match", files={"file": ("names.csv", content)})


def test_match_endpoint(companies):
    companies.insert_many([dict(c) for c in COMPANIES])
    body = post("id,Company Name,company\n1,x,Tata Motors Ltd\n2,x,\n3,x,TATA MOTORS\n").json()
    assert body["names_received"] == 2
    assert body["summary"] == {"matched": 1}
    assert body["results"][0]["official_name"] == "TATA MOTORS LIMITED"


@pytest.mark.parametrize("content, status", [
    ("city\nPune\n", 400),
    ("", 400),
    ("name\n\n", 400),
    ("name\nTata Motors\n", 503),  # nothing loaded yet
])
def test_bad_uploads_get_a_clear_error(companies, content, status):
    response = post(content)
    assert response.status_code == status
    assert response.json()["detail"]
