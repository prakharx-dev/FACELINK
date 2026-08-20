# Collection Relationships

```text
officers ───────────────┐
   │                     │
   ├── assigned ──> missing_persons
   ├── reviews ────> matches
   └── receives ───> notifications

missing_persons <── case_id ── matches ── sighting_id ──> sightings
       │                                      │
       └── reference_images + embedding_id    └── detected_faces + media paths
```

## Ownership and lifecycle

- `missing_persons` owns the case lifecycle and the current searchable embedding reference.
- `sightings` owns submitted evidence metadata and processing state.
- `matches` is append-oriented review evidence. Do not overwrite the AI score after creation; add a new match record for a new model run if reproducibility matters.
- `notifications` is a user-facing projection of events and can be regenerated from domain events later if required.
- `officers` is referenced by stable `officer_id`, not by copied profile data.

## Relationship rules

1. A case can have many sightings and matches.
2. A sighting can produce many candidate matches, including candidates for different cases.
3. An officer can be assigned many cases and can make many match decisions.
4. Deleting an officer is not a normal operation; deactivate the account and preserve historical references.
5. Media and FAISS vectors are external assets. Database records must retain only safe relative paths and identifiers.
