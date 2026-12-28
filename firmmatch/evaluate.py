"""Step 5: measure accuracy on hand-checked names: python -m firmmatch.evaluate"""
import csv
import sys
from collections import Counter
from pathlib import Path

from firmmatch.load import get_collection
from firmmatch.match import Matcher
from firmmatch.names import standardise

LABELS = Path("labels/names.csv")


def judge(expected_lei: str, answer: dict) -> str:
    """Compare one answer with the hand-checked truth."""
    result = answer["result"]
    if result == "needs_review":
        listed = expected_lei in [c["lei"] for c in answer["candidates"]]
        if not expected_lei:
            return "review: company is not in the data"
        return "review: right company listed" if listed else "review: right company not listed"
    if result == "matched":
        return "correct match" if answer["lei"] == expected_lei else "WRONG match"
    return "missed" if expected_lei else "correct no-match"


def main() -> None:
    with LABELS.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    unchecked = [r["id"] for r in rows if r["checked"].strip().lower() != "yes"]
    if unchecked:
        sys.exit(f"{len(unchecked)} of {len(rows)} labels have not been checked by a person yet")

    companies = list(get_collection().find({}, {"_id": 0}))
    matcher = Matcher(companies)
    tally = Counter()
    for row in rows:
        answer = matcher.match(standardise(row["messy_name"]))
        verdict = judge(row["expected_lei"], answer)
        tally[verdict] += 1
        if not verdict.startswith("correct"):
            got = answer.get("official_name") or answer["reason"]
            print(f"{verdict:36} {row['messy_name']}  ->  {got} ({answer['score']})")

    right, wrong = tally["correct match"], tally["WRONG match"]
    print(f"\n{len(rows)} names against {len(companies)} companies")
    for verdict, count in tally.most_common():
        print(f"  {count:3}  {verdict}")
    print(f"Fully automatic and correct: {right + tally['correct no-match']}/{len(rows)}")
    print(f"Of the names it matched itself, correct: {right}/{right + wrong}")


if __name__ == "__main__":
    main()
