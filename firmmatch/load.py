"""Step 3: save clean records in MongoDB, one document per LEI."""
import json
import os
from itertools import batched
from pathlib import Path

from pymongo import ASCENDING, MongoClient, UpdateOne
from pymongo.collection import Collection


def get_collection() -> Collection:
    client = MongoClient(
        os.getenv("MONGO_URL", "mongodb://localhost:27017"), serverSelectionTimeoutMS=5000
    )
    return client[os.getenv("MONGO_DB", "firmmatch")]["companies"]


def load(clean_path: Path, collection: Collection) -> dict[str, int]:
    """Insert new companies and update known ones. Safe to run again and again."""
    collection.create_index([("lei", ASCENDING)], unique=True)
    counts = {"inserted": 0, "changed": 0, "unchanged": 0}
    with clean_path.open(encoding="utf-8") as lines:
        for batch in batched(lines, 1000):
            companies = [json.loads(line) for line in batch]
            result = collection.bulk_write(
                [UpdateOne({"lei": c["lei"]}, {"$set": c}, upsert=True) for c in companies],
                ordered=False,
            )
            counts["inserted"] += result.upserted_count
            counts["changed"] += result.modified_count
            counts["unchanged"] += result.matched_count - result.modified_count
    return counts
