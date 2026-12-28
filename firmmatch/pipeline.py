"""Run the pipeline: python -m firmmatch.pipeline [extract] [transform]

With no arguments every step runs in order.
"""
import logging
import sys
from pathlib import Path

from firmmatch.extract import extract
from firmmatch.transform import transform

DATA = Path("data")
log = logging.getLogger("firmmatch")


def run_extract() -> None:
    log.info("extracted %s records", extract(DATA / "raw.jsonl"))


def run_transform() -> None:
    kept, rejected = transform(DATA / "raw.jsonl", DATA / "clean.jsonl", DATA / "rejects.jsonl")
    log.info("kept %s, rejected %s (reasons in data/rejects.jsonl)", kept, rejected)


STEPS = {"extract": run_extract, "transform": run_transform}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    wanted = sys.argv[1:] or list(STEPS)
    if unknown := set(wanted) - set(STEPS):
        sys.exit(f"Unknown step {', '.join(unknown)}. Choose from: {', '.join(STEPS)}")
    for step in wanted:
        STEPS[step]()


if __name__ == "__main__":
    main()
