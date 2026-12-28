"""Turn the many ways of writing a company name into one standard form."""
import re
import unicodedata

# Every spelling on the left becomes the word on the right.
WORDS = {
    "LTD": "LIMITED", "LIMTED": "LIMITED", "LTDA": "LIMITED",
    "PVT": "PRIVATE", "PVTLTD": "PRIVATE LIMITED",
    "CO": "COMPANY", "CORP": "CORPORATION", "INC": "INCORPORATED",
    "INTL": "INTERNATIONAL", "IND": "INDUSTRIES", "INDS": "INDUSTRIES",
    "MFG": "MANUFACTURING", "ENGG": "ENGINEERING", "TECH": "TECHNOLOGIES",
    "BROS": "BROTHERS", "SVCS": "SERVICES",
}
LEGAL_ENDING = re.compile(
    r"\s+(PRIVATE LIMITED|LIMITED|LLP|PRIVATE)$"
)


def standardise(name: str) -> str:
    """'M/s. Tata Motors (P) Ltd.' -> 'TATA MOTORS PRIVATE LIMITED'"""
    text = unicodedata.normalize("NFKD", name)
    text = "".join(c for c in text if not unicodedata.combining(c)).upper()
    text = re.sub(r"^\s*M/S\b\.?", " ", text)
    text = text.replace("&", " AND ")
    text = re.sub(r"['’`]", "", text)
    text = re.sub(r"[^\w\s]|_", " ", text)
    text = " ".join(WORDS.get(word, word) for word in text.split())
    text = re.sub(r"\bP LIMITED$", "PRIVATE LIMITED", text)
    # Join initials so "S.K.", "S K" and "SK" agree, and L.L.P. becomes LLP.
    text = re.sub(r"\b[A-Z](?: [A-Z]\b)+", lambda m: m[0].replace(" ", ""), text)
    return re.sub(r"\bLIMITED LIABILITY PARTNERSHIP$", "LLP", text)


def split_legal_form(standard_name: str) -> tuple[str, str]:
    """'TATA MOTORS PRIVATE LIMITED' -> ('TATA MOTORS', 'PRIVATE LIMITED')"""
    found = LEGAL_ENDING.search(standard_name)
    if not found:
        return standard_name, ""
    return standard_name[: found.start()], found[1]
