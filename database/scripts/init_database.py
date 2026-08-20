"""Create the FaceLink MongoDB database and collection validators.

This script creates only the five collections required by FaceLink. It does
not create users, authentication records, media files, or FAISS vectors.
"""

import os
from typing import Any

from pymongo import MongoClient


COLLECTIONS: dict[str, dict[str, Any]] = {
    "officers": {
        "required": ["officer_id", "email", "password_hash", "role", "first_name", "last_name", "department", "is_active", "created_at", "updated_at"],
        "properties": {
            "officer_id": {"bsonType": "string"}, "email": {"bsonType": "string"}, "password_hash": {"bsonType": "string"},
            "role": {"enum": ["officer", "supervisor"]}, "first_name": {"bsonType": "string"}, "last_name": {"bsonType": "string"},
            "department": {"bsonType": "object", "required": ["name"], "properties": {"name": {"bsonType": "string"}, "code": {"bsonType": "string"}}},
            "is_active": {"bsonType": "bool"}, "created_at": {"bsonType": "date"}, "updated_at": {"bsonType": "date"}
        }
    },
    "missing_persons": {
        "required": ["case_id", "person", "guardian", "last_seen", "reference_images", "status", "priority", "created_at", "updated_at"],
        "properties": {
            "case_id": {"bsonType": "string"}, "person": {"bsonType": "object", "required": ["first_name", "last_name"]},
            "guardian": {"bsonType": "object", "required": ["name", "relationship"]}, "last_seen": {"bsonType": "object", "required": ["at", "description"]},
            "reference_images": {"bsonType": "array", "minItems": 1}, "status": {"enum": ["active", "under_review", "found", "closed", "archived"]},
            "priority": {"enum": ["critical", "high", "medium", "low"]}, "created_at": {"bsonType": "date"}, "updated_at": {"bsonType": "date"}
        }
    },
    "sightings": {
        "required": ["sighting_id", "source", "is_anonymous", "media", "status", "created_at", "updated_at"],
        "properties": {
            "sighting_id": {"bsonType": "string"}, "source": {"enum": ["public", "officer", "cctv", "live_surveillance"]},
            "is_anonymous": {"bsonType": "bool"}, "media": {"bsonType": "array", "minItems": 1},
            "status": {"enum": ["received", "processing", "processed", "reviewed", "closed", "rejected"]},
            "created_at": {"bsonType": "date"}, "updated_at": {"bsonType": "date"}
        }
    },
    "matches": {
        "required": ["match_id", "case_id", "sighting_id", "face_id", "similarity_score", "confidence", "model", "verification_status", "created_at", "updated_at"],
        "properties": {
            "match_id": {"bsonType": "string"}, "case_id": {"bsonType": "string"}, "sighting_id": {"bsonType": "string"}, "face_id": {"bsonType": "string"},
            "similarity_score": {"bsonType": "double", "minimum": 0, "maximum": 1}, "confidence": {"bsonType": ["double", "int", "long"], "minimum": 0, "maximum": 100},
            "verification_status": {"enum": ["new", "under_review", "confirmed", "rejected", "escalated"]},
            "created_at": {"bsonType": "date"}, "updated_at": {"bsonType": "date"}
        }
    },
    "notifications": {
        "required": ["notification_id", "officer_id", "type", "title", "message", "is_read", "created_at"],
        "properties": {
            "notification_id": {"bsonType": "string"}, "officer_id": {"bsonType": "string"},
            "type": {"enum": ["match", "case_update", "assignment", "sighting", "system"]}, "title": {"bsonType": "string"},
            "message": {"bsonType": "string"}, "is_read": {"bsonType": "bool"}, "created_at": {"bsonType": "date"}
        }
    }
}


def main() -> None:
    uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    database_name = os.getenv("MONGODB_DATABASE", "facelink")
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    database = client[database_name]

    existing = set(database.list_collection_names())
    for name, definition in COLLECTIONS.items():
        options = {"validator": {"$jsonSchema": {"bsonType": "object", "required": definition["required"], "properties": definition["properties"]}}, "validationLevel": "strict", "validationAction": "error"}
        if name not in existing:
            database.create_collection(name, **options)
        else:
            database.command({"collMod": name, **options})
        print(f"Initialized validator for {database_name}.{name}")
    client.close()


if __name__ == "__main__":
    main()
