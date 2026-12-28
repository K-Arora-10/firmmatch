"""The web API. Try it in a browser at http://localhost:8000/docs"""
import csv
import io
from collections import Counter

from fastapi import FastAPI, HTTPException, UploadFile

from firmmatch.load import get_collection
from firmmatch.match import Matcher, match_names

MAX_BYTES = 1_000_000
MAX_NAMES = 5_000
NAME_COLUMNS = ("company_name", "company", "name")

app = FastAPI(title="FirmMatch")


def read_names(content: bytes) -> list[str]:
    """Pull the company names out of an uploaded CSV."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("cp1252", errors="replace")  # how Excel on Windows often saves
    try:
        rows = csv.DictReader(io.StringIO(text, newline=""))
        headers = {(h or "").strip().lower(): h for h in rows.fieldnames or []}
        column = next((headers[c] for c in NAME_COLUMNS if c in headers), None)
        if column is None:
            raise HTTPException(400, f"The CSV needs a column called {' or '.join(NAME_COLUMNS)}")
        names = [name for row in rows if (name := (row[column] or "").strip())]
    except csv.Error as error:
        raise HTTPException(400, f"Could not read that CSV: {error}")
    if not names:
        raise HTTPException(400, "The CSV has no company names in it")
    if len(names) > MAX_NAMES:
        raise HTTPException(413, f"Please send at most {MAX_NAMES} names at a time")
    return names


@app.get("/health")
def health() -> dict:
    return {"companies": get_collection().estimated_document_count()}


@app.post("/match")
def match(file: UploadFile) -> dict:
    content = file.file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "Please keep the CSV under 1 MB")
    names = read_names(content)
    # Read fresh each time, so results always reflect the latest pipeline run.
    companies = list(get_collection().find({}, {"_id": 0}))
    if not companies:
        raise HTTPException(503, "No companies loaded yet. Run the pipeline first.")
    results = match_names(names, Matcher(companies))
    return {
        "names_received": len(names),
        "summary": Counter(r["result"] for r in results),
        "results": results,
    }
