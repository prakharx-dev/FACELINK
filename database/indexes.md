# MongoDB Indexes

Run these definitions through the initialization script or apply them manually.

## Officers

```javascript
db.officers.createIndex({ officer_id: 1 }, { unique: true, name: "uq_officers_officer_id" });
db.officers.createIndex({ email: 1 }, { unique: true, name: "uq_officers_email" });
db.officers.createIndex({ "department.code": 1, is_active: 1 }, { name: "ix_officers_department_active" });
```

## Missing persons

```javascript
db.missing_persons.createIndex({ case_id: 1 }, { unique: true, name: "uq_missing_persons_case_id" });
db.missing_persons.createIndex({ status: 1, priority: 1, updated_at: -1 }, { name: "ix_missing_persons_status_priority_updated" });
db.missing_persons.createIndex({ assigned_officer_id: 1, status: 1 }, { name: "ix_missing_persons_assignee_status" });
db.missing_persons.createIndex({ "last_seen.location": "2dsphere" }, { name: "ix_missing_persons_last_seen_location" });
db.missing_persons.createIndex({ embedding_id: 1 }, { sparse: true, name: "ix_missing_persons_embedding_id" });
db.missing_persons.createIndex({ "person.first_name": 1, "person.last_name": 1 }, { name: "ix_missing_persons_name" });
```

## Sightings

```javascript
db.sightings.createIndex({ sighting_id: 1 }, { unique: true, name: "uq_sightings_sighting_id" });
db.sightings.createIndex({ status: 1, created_at: -1 }, { name: "ix_sightings_status_created" });
db.sightings.createIndex({ source: 1, created_at: -1 }, { name: "ix_sightings_source_created" });
db.sightings.createIndex({ location: "2dsphere" }, { sparse: true, name: "ix_sightings_location" });
db.sightings.createIndex({ "detected_faces.embedding_id": 1 }, { sparse: true, name: "ix_sightings_detected_embedding" });
```

## Matches

```javascript
db.matches.createIndex({ match_id: 1 }, { unique: true, name: "uq_matches_match_id" });
db.matches.createIndex({ case_id: 1, verification_status: 1, confidence: -1 }, { name: "ix_matches_case_review" });
db.matches.createIndex({ sighting_id: 1, created_at: -1 }, { name: "ix_matches_sighting_created" });
db.matches.createIndex({ verification_status: 1, created_at: -1 }, { name: "ix_matches_status_created" });
db.matches.createIndex({ "officer_decision.officer_id": 1, "officer_decision.decided_at": -1 }, { sparse: true, name: "ix_matches_decision_officer" });
```

## Notifications

```javascript
db.notifications.createIndex({ notification_id: 1 }, { unique: true, name: "uq_notifications_notification_id" });
db.notifications.createIndex({ officer_id: 1, is_read: 1, created_at: -1 }, { name: "ix_notifications_officer_unread" });
db.notifications.createIndex({ officer_id: 1, created_at: -1 }, { name: "ix_notifications_officer_created" });
```

## Index guidance

- Use 2dsphere indexes only with valid GeoJSON points.
- Sparse embedding indexes prevent documents waiting for AI processing from creating null-key collisions.
- Revisit indexes after observing production query plans; avoid adding indexes for fields that are not queried.
