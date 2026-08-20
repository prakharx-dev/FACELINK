"""Create the production query indexes for FaceLink collections."""

import os

from pymongo import ASCENDING, DESCENDING, GEOSPHERE, MongoClient


INDEXES = {
    "officers": [([('officer_id', ASCENDING)], {"unique": True, "name": "uq_officers_officer_id"}), ([('email', ASCENDING)], {"unique": True, "name": "uq_officers_email"}), ([('department.code', ASCENDING), ('is_active', ASCENDING)], {"name": "ix_officers_department_active"})],
    "missing_persons": [([('case_id', ASCENDING)], {"unique": True, "name": "uq_missing_persons_case_id"}), ([('status', ASCENDING), ('priority', ASCENDING), ('updated_at', DESCENDING)], {"name": "ix_missing_persons_status_priority_updated"}), ([('assigned_officer_id', ASCENDING), ('status', ASCENDING)], {"name": "ix_missing_persons_assignee_status"}), ([('last_seen.location', GEOSPHERE)], {"name": "ix_missing_persons_last_seen_location"}), ([('embedding_id', ASCENDING)], {"sparse": True, "name": "ix_missing_persons_embedding_id"})],
    "sightings": [([('sighting_id', ASCENDING)], {"unique": True, "name": "uq_sightings_sighting_id"}), ([('status', ASCENDING), ('created_at', DESCENDING)], {"name": "ix_sightings_status_created"}), ([('source', ASCENDING), ('created_at', DESCENDING)], {"name": "ix_sightings_source_created"}), ([('location', GEOSPHERE)], {"sparse": True, "name": "ix_sightings_location"}), ([('detected_faces.embedding_id', ASCENDING)], {"sparse": True, "name": "ix_sightings_detected_embedding"})],
    "matches": [([('match_id', ASCENDING)], {"unique": True, "name": "uq_matches_match_id"}), ([('case_id', ASCENDING), ('verification_status', ASCENDING), ('confidence', DESCENDING)], {"name": "ix_matches_case_review"}), ([('sighting_id', ASCENDING), ('created_at', DESCENDING)], {"name": "ix_matches_sighting_created"}), ([('verification_status', ASCENDING), ('created_at', DESCENDING)], {"name": "ix_matches_status_created"})],
    "notifications": [([('notification_id', ASCENDING)], {"unique": True, "name": "uq_notifications_notification_id"}), ([('officer_id', ASCENDING), ('is_read', ASCENDING), ('created_at', DESCENDING)], {"name": "ix_notifications_officer_unread"}), ([('officer_id', ASCENDING), ('created_at', DESCENDING)], {"name": "ix_notifications_officer_created"})]
}


def ensure_indexes(database) -> None:
    for collection_name, definitions in INDEXES.items():
        collection = database[collection_name]
        for keys, options in definitions:
            collection.create_index(keys, **options)
            print(f"Created/verified {collection_name}.{options['name']}")


def main() -> None:
    client = MongoClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017"), serverSelectionTimeoutMS=5000)
    ensure_indexes(client[os.getenv("MONGODB_DATABASE", "facelink")])
    client.close()


if __name__ == "__main__":
    main()
