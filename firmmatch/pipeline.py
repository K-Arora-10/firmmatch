"""Run the pipeline: python -m firmmatch.pipeline"""
import logging
from pathlib import Path

from firmmatch.extract import extract

DATA = Path("data")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    count = extract(DATA / "raw.jsonl")
    logging.info("extracted %s records", count)


if __name__ == "__main__":
    main()
