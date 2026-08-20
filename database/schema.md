# FaceLink MongoDB Schema

All documents use MongoDB's generated `_id` as their primary key. Application-facing identifiers are stable strings such as `case_id`, `sighting_id`, and `match_id`.

## Common conventions

| Convention    | Rule                                                                                                                   |
| ------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Timestamps    | BSON `Date`, UTC; `created_at` is immutable and `updated_at` changes on mutation                                       |
| Media storage | Binary media is stored in Cloudinary; MongoDB stores the Cloudinary URL, public ID, and integrity metadata             |
| IDs           | Uppercase prefix plus numeric sequence for human-facing IDs                                                            |
| Embeddings    | Face vectors are stored in the AI Engine's local FAISS/NumPy index; MongoDB stores embedding IDs and index status only |
| Nullability   | Optional values are omitted or set to `null`; required fields are always present                                       |
| Deletion      | Use status/archive fields; do not delete evidence records during normal operations                                     |

## Media asset contract

All uploaded reference images, sighting media, CCTV media, and surveillance
detection screenshots use this Cloudinary-backed shape when persisted in MongoDB:

```json
{
  "secure_url": "string, required",
  "public_id": "string, required, unique within the Cloudinary resource scope",
  "resource_type": "string, required, image|video",
  "mime_type": "string, required",
  "size_bytes": "number, required",
  "sha256": "string, required, content checksum",
  "created_at": "date, required"
}
```

`path` is retained only as an optional legacy compatibility field. New uploads
must use `secure_url` and `public_id`. The application uses `public_id` for
Cloudinary deletion and `secure_url` for AI Engine downloads and browser access.

## `officers`

Purpose: department users who can manage cases, review matches, and receive notifications.

```json
{
  "_id": "ObjectId",
  "officer_id": "string, required, unique",
  "email": "string, required, unique, normalized lowercase",
  "password_hash": "string, required",
  "role": "string, required, one of officer|supervisor",
  "first_name": "string, required",
  "last_name": "string, required",
  "department": { "name": "string, required", "code": "string, optional" },
  "phone": "string, optional",
  "profile_image_path": "string, optional",
  "is_active": "boolean, default true",
  "last_login_at": "date, optional",
  "created_at": "date, required",
  "updated_at": "date, required"
}
```

Validation: email is normalized and valid; role is controlled; inactive officers cannot receive new assignments. `password_hash` contains a one-way hash, never a plaintext password.

## `missing_persons`

Purpose: authoritative case record for a missing person.

```json
{
  "_id": "ObjectId",
  "case_id": "string, required, unique",
  "person": {
    "first_name": "string, required",
    "middle_name": "string, optional",
    "last_name": "string, required",
    "date_of_birth": "date, optional",
    "gender": "string, optional",
    "height_cm": "number, optional",
    "weight_kg": "number, optional",
    "eye_color": "string, optional",
    "hair_color": "string, optional",
    "identifying_features": "string, optional"
  },
  "guardian": {
    "name": "string, required",
    "relationship": "string, required",
    "phone": "string, optional",
    "email": "string, optional"
  },
  "last_seen": {
    "at": "date, required",
    "description": "string, required",
    "location": {
      "type": "Point",
      "coordinates": ["longitude", "latitude"],
      "address": "string, optional",
      "city": "string, optional",
      "country": "string, optional"
    }
  },
  "medical": {
    "conditions": ["string"],
    "medications": ["string"],
    "notes": "string, optional"
  },
  "reference_images": [
    {
      "secure_url": "string, required",
      "public_id": "string, required",
      "resource_type": "image",
      "mime_type": "string, required",
      "size_bytes": "number, required",
      "sha256": "string, required",
      "created_at": "date, required",
      "path": "string, optional legacy field",
      "embedding_id": "string, optional"
    }
  ],
  "ai_indexing": {
    "status": "string, required, pending|indexed|failed",
    "embedding_count": "number, optional",
    "error": "string, optional"
  },
  "status": "string, required, one of active|under_review|found|closed|archived",
  "priority": "string, required, one of critical|high|medium|low",
  "assigned_officer_id": "string, optional, references officers.officer_id",
  "created_at": "date, required",
  "updated_at": "date, required",
  "closed_at": "date, optional"
}
```

Validation: `last_seen.location` uses GeoJSON `[longitude, latitude]`; latitude is -90..90 and longitude is -180..180. `reference_images` must contain at least one item before a case enters `active`. Each reference image may receive an `embedding_id` after AI indexing; `ai_indexing.status` remains `pending` until background indexing completes.

## `sightings`

Purpose: evidence submitted anonymously by the public or by an officer.

```json
{
  "_id": "ObjectId",
  "sighting_id": "string, required, unique",
  "source": "string, required, one of public|officer|cctv|live_surveillance",
  "submitted_by_officer_id": "string, optional, references officers.officer_id",
  "is_anonymous": "boolean, required, default true",
  "contact": {
    "name": "string, optional",
    "email": "string, optional",
    "phone": "string, optional"
  },
  "media": [
    {
      "secure_url": "string, required",
      "public_id": "string, required",
      "resource_type": "string, required, image|video",
      "mime_type": "string, required",
      "size_bytes": "number, required",
      "sha256": "string, required",
      "duration_seconds": "number, optional",
      "created_at": "date, required",
      "path": "string, optional legacy field"
    }
  ],
  "location": {
    "type": "Point",
    "coordinates": ["longitude", "latitude"],
    "address": "string, optional",
    "city": "string, optional"
  },
  "description": "string, optional",
  "detected_faces": [
    {
      "face_id": "string, required",
      "frame_reference": "string, optional",
      "bounding_box": {
        "x": "number",
        "y": "number",
        "width": "number",
        "height": "number"
      },
      "embedding_id": "string, optional",
      "processed_at": "date, optional"
    }
  ],
  "possible_match_ids": ["string, references matches.match_id"],
  "status": "string, required, one of received|processing|processed|reviewed|closed|rejected",
  "captured_at": "date, optional",
  "created_at": "date, required",
  "updated_at": "date, required"
}
```

Validation: at least one media item is required; `source=public` defaults to anonymous; public contact fields are optional. New media must contain a valid Cloudinary `secure_url`, `public_id`, MIME type, size, and SHA-256 checksum. Legacy local `path` values are accepted only for backward compatibility and must not contain user-controlled absolute paths.

## `matches`

Purpose: explainable AI candidate link between one detected face and one missing-person case.

```json
{
  "_id": "ObjectId",
  "match_id": "string, required, unique",
  "case_id": "string, required, references missing_persons.case_id",
  "sighting_id": "string, required, references sightings.sighting_id",
  "face_id": "string, required",
  "similarity_score": "number, required, 0..1",
  "confidence": "number, required, 0..100",
  "model": {
    "face_detector": "string, required",
    "embedding_model": "string, required",
    "vector_index": "string, required",
    "version": "string, required"
  },
  "verification_status": "string, required, one of new|under_review|confirmed|rejected|escalated",
  "officer_decision": {
    "officer_id": "string, optional, references officers.officer_id",
    "decision": "string, optional, one of confirm|reject|escalate",
    "notes": "string, optional",
    "decided_at": "date, optional"
  },
  "created_at": "date, required",
  "updated_at": "date, required"
}
```

Validation: `similarity_score` is normalized to 0..1; `confidence` is 0..100. A match may be confirmed only when officer, decision, and decision timestamp are present. AI output alone cannot change a case to `found`.

## `notifications`

Purpose: durable, officer-specific alerts for assignments, matches, and case changes.

```json
{
  "_id": "ObjectId",
  "notification_id": "string, required, unique",
  "officer_id": "string, required, references officers.officer_id",
  "type": "string, required, one of match|case_update|assignment|sighting|system",
  "title": "string, required",
  "message": "string, required",
  "entity": { "type": "string, optional", "id": "string, optional" },
  "is_read": "boolean, required, default false",
  "read_at": "date, optional",
  "created_at": "date, required"
}
```

Validation: `read_at` is required when `is_read=true`; entity references are optional for system notifications.
