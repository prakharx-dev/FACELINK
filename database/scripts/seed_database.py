"""Load the checked-in sample JSON documents into a local FaceLink database."""

import json
import os
from datetime import datetime
from pathlib import Path

from pymongo import MongoClient

from create_indexes import ensure_indexes


ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT / "sample-data"
COLLECTIONS = ("officers", "missing_persons", "sightings", "matches", "notifications")
KEYS = {"officers": "officer_id", "missing_persons": "case_id", "sightings": "sighting_id", "matches": "match_id", "notifications": "notification_id"}


def parse_dates(value):
    if isinstance(value, dict):
        return {key: parse_dates(item) for key, item in value.items()}
    if isinstance(value, list):
        return [parse_dates(item) for item in value]
    if isinstance(value, str) and value.endswith("Z") and "T" in value:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value


def main() -> None:
    client = MongoClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017"), serverSelectionTimeoutMS=5000)
    database = client[os.getenv("MONGODB_DATABASE", "facelink")]
    for collection_name in COLLECTIONS:
        documents = json.loads((SAMPLE_DIR / f"{collection_name}.json").read_text(encoding="utf-8"))
        collection = database[collection_name]
        for document in documents:
            document = parse_dates(document)
            collection.replace_one({KEYS[collection_name]: document[KEYS[collection_name]]}, document, upsert=True)
        print(f"Seeded {len(documents)} documents into {collection_name}")
    ensure_indexes(database)
    client.close()


if __name__ == "__main__":
    main()
