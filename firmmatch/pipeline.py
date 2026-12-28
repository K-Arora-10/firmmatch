"""Run the pipeline: python -m firmmatch.pipeline [extract] [transform] [load]

With no arguments every step runs in order.
"""
import logging
import os
import sys
from pathlib import Path

from firmmatch.extract import extract
from firmmatch.load import get_collection, load
from firmmatch.transform import transform

DATA = Path(os.getenv("FIRMMATCH_DATA", "data"))
log = logging.getLogger("firmmatch")


def run_extract() -> None:
    log.info("extracted %s records", extract(DATA / "raw.jsonl"))


def run_transform() -> None:
    kept, rejected = transform(DATA / "raw.jsonl", DATA / "clean.jsonl", DATA / "rejects.jsonl")
    log.info("kept %s, rejected %s (reasons in %s)", kept, rejected, DATA / "rejects.jsonl")


def run_load() -> None:
    companies = get_collection()
    counts = load(DATA / "clean.jsonl", companies)
    log.info("loaded %s; %s companies in MongoDB", counts, companies.count_documents({}))


STEPS = {"extract": run_extract, "transform": run_transform, "load": run_load}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    wanted = sys.argv[1:] or list(STEPS)
    if unknown := set(wanted) - set(STEPS):
        sys.exit(f"Unknown step {', '.join(unknown)}. Choose from: {', '.join(STEPS)}")
    for step in wanted:
        STEPS[step]()


if __name__ == "__main__":
    main()
