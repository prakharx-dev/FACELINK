# FaceLink Database

This directory documents and initializes the MongoDB database used by FaceLink. MongoDB stores operational metadata only. Uploaded media lives under `storage/`, while face vectors live in the AI Engine index.

## Collections

- `officers` — authorized department users and profile metadata.
- `missing_persons` — case, guardian, last-seen, medical, and reference-image metadata.
- `sightings` — public/officer media reports and processing results.
- `matches` — AI candidate links and officer decisions.
- `notifications` — officer alerts and read state.

See [schema.md](schema.md), [collections.md](collections.md), and [indexes.md](indexes.md) for details.

## Local initialization

```powershell
pip install pymongo
$env:MONGODB_URI = "mongodb://localhost:27017"
$env:MONGODB_DATABASE = "facelink"
python database/scripts/init_database.py
python database/scripts/create_indexes.py
python database/scripts/seed_database.py
```

The backend also verifies its core indexes during startup. The scripts are useful for first-time setup and seed data only.

## Data rules

- Use UTC timestamps.
- Keep status values controlled and indexed.
- Store relative media paths, never binary files in MongoDB.
- Store embedding IDs and metadata, never face vectors in MongoDB.
- Treat AI results as suggestions; officer verification remains authoritative.

