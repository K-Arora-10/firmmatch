"""Step 4: find the official record for each messy company name.

A name is only "matched" when one company is clearly the right one. Anything
doubtful is "needs_review", with the best candidates listed for a person to check.
"""
import re

from rapidfuzz import fuzz, process

from firmmatch.names import split_legal_form, standardise

MATCH_SCORE = 90  # at or above: accept, unless one of the doubts below applies
REVIEW_SCORE = 70  # below: treat as not in our data
CLEAR_LEAD = 3  # points the winner must be ahead of the runner-up
FORM_PENALTY = 5  # both names state a legal form, and they disagree


class Matcher:
    def __init__(self, companies: list[dict]):
        self.companies = companies
        self.cores = [c["core_name"] for c in companies]

    def candidates(self, standard: str, limit: int = 5) -> list[tuple[float, dict]]:
        """The closest companies as (score, company), best first."""
        core, form = split_legal_form(standard)
        # Exact names are looked up separately so a crowd of near ones can't hide them.
        found = {i: 100.0 for i, c in enumerate(self.cores) if c == core}
        close = process.extract(
            core, self.cores, scorer=fuzz.token_sort_ratio, limit=limit, score_cutoff=REVIEW_SCORE
        )
        found.update({i: score for _, score, i in close})
        ranked = []
        for i, score in found.items():
            company = self.companies[i]
            if form and company["legal_form"] and form != company["legal_form"]:
                score -= FORM_PENALTY
            ranked.append((round(score, 1), company))
        # On equal scores, a company that is still active comes first.
        ranked.sort(key=lambda r: (-r[0], r[1]["status"] != "ACTIVE", r[1]["lei"]))
        return ranked[:limit]

    def match(self, standard: str) -> dict:
        ranked = [r for r in self.candidates(standard) if r[0] >= REVIEW_SCORE]
        if not ranked:
            return {"result": "no_match", "reason": "nothing similar enough", "score": None}
        score, best = ranked[0]
        doubt = find_doubt(standard, ranked)
        answer = {
            "result": "needs_review" if doubt else "matched",
            "reason": doubt,
            "score": score,
        }
        if doubt:
            answer["candidates"] = [describe(c) | {"score": s} for s, c in ranked[:3]]
        else:
            answer |= describe(best)
        return answer


def find_doubt(standard: str, ranked: list[tuple[float, dict]]) -> str | None:
    """Why a person should look at this match, or None if it is safe."""
    score, best = ranked[0]
    if score < MATCH_SCORE:
        return "weak match"
    if re.findall(r"\d+", standard) != re.findall(r"\d+", best["standard_name"]):
        return "numbers in the name differ"
    for other_score, other in ranked[1:]:
        # An old inactive record with the very same name is not a real rival.
        same_name = other["standard_name"] == best["standard_name"]
        if same_name and best["status"] == "ACTIVE" and other["status"] == "INACTIVE":
            continue
        if score - other_score < CLEAR_LEAD:
            return "more than one company fits"
    return None


def describe(company: dict) -> dict:
    return {
        "official_name": company["name"],
        "lei": company["lei"],
        "address": company["address"],
        "status": company["status"],
    }


def match_names(names: list[str], matcher: Matcher) -> list[dict]:
    """One result per distinct company. `inputs` lists every spelling merged into it."""
    groups: dict[str, list[str]] = {}
    for name in names:
        groups.setdefault(standardise(name), []).append(name)

    results: dict[str, dict] = {}
    for standard, inputs in groups.items():
        answer = {"inputs": inputs} | matcher.match(standard)
        # Different spellings that lead to the same company become one result too.
        key = answer.get("lei") or f"name:{standard}"
        if key in results:
            results[key]["inputs"] += inputs
            results[key]["score"] = min(results[key]["score"], answer["score"])
        else:
            results[key] = answer
    return list(results.values())
