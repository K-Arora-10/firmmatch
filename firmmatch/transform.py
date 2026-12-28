"""Step 2: clean and validate raw records, and write down why any were rejected."""
import json
from pathlib import Path

from pydantic import ValidationError

from firmmatch.models import Company


def reject_reason(error: Exception) -> str:
    if isinstance(error, ValidationError):
        return "; ".join(f"{e['loc'][0]}: {e['msg']}" for e in error.errors())
    return f"unexpected record shape: {type(error).__name__} {error}"


def transform(raw_path: Path, clean_path: Path, rejects_path: Path) -> tuple[int, int]:
    """Returns (records kept, records rejected)."""
    kept = rejected = 0
    with (
        raw_path.open(encoding="utf-8") as raw,
        clean_path.open("w", encoding="utf-8") as clean,
        rejects_path.open("w", encoding="utf-8") as rejects,
    ):
        for line in raw:
            record = json.loads(line)
            try:
                company = Company.from_gleif(record)
            except (ValidationError, KeyError, TypeError, AttributeError) as error:
                row = {"lei": record.get("id"), "reason": reject_reason(error)}
                rejects.write(json.dumps(row, ensure_ascii=False) + "\n")
                rejected += 1
            else:
                clean.write(company.model_dump_json() + "\n")
                kept += 1
    return kept, rejected
