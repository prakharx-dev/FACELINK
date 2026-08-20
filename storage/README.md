# FaceLink Runtime Storage

This directory is the local filesystem boundary for uploaded media. The backend writes files beneath `storage/uploads/` and stores only relative paths, MIME metadata, hashes, and timestamps in MongoDB.

## Categories

- `storage/uploads/sightings/` — public or officer sighting images and videos.
- `storage/uploads/cctv/` — officer-uploaded CCTV footage.

The AI Engine stores its vector index and metadata under `ai-engine/storage/` by default.

## Rules

- Do not commit uploaded media or generated indexes.
- Keep this directory writable by the backend process.
- Use an object-storage service and encrypted volumes for production deployments.
- Apply retention and deletion policies appropriate for sensitive missing-person evidence.

