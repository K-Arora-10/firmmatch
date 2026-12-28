import pytest

from firmmatch.evaluate import judge

REVIEW = {"result": "needs_review", "candidates": [{"lei": "A"}]}


@pytest.mark.parametrize("expected, answer, verdict", [
    ("A", {"result": "matched", "lei": "A"}, "correct match"),
    ("A", {"result": "matched", "lei": "B"}, "WRONG match"),
    ("", {"result": "matched", "lei": "B"}, "WRONG match"),
    ("", {"result": "no_match"}, "correct no-match"),
    ("A", {"result": "no_match"}, "missed"),
    ("A", REVIEW, "review: right company listed"),
    ("B", REVIEW, "review: right company not listed"),
    ("", REVIEW, "review: company is not in the data"),
])
def test_judge(expected, answer, verdict):
    assert judge(expected, answer) == verdict
