# FaceLink Project Status and AI Handoff

Last updated: 8 August 2026  
Project: FaceLink — AI-based missing-person identification platform  
Repository root: `C:\Users\Prakhar kumar\Desktop\FACELINK`

## Purpose

FaceLink helps authorized officers investigate missing-person cases by combining:

- Public image and video sighting reports
- Officer-registered missing-person cases
- ArcFace facial embeddings
- MediaPipe/OpenCV face detection
- FAISS vector search
- CCTV, webcam, USB, Android IP camera, and RTSP surveillance
- Officer verification and notification workflows

The AI only suggests possible matches. The final decision always remains with an authorized officer.

## Current completion stage

Core platform: implemented  
Frontend demo workspace: implemented  
FastAPI/MongoDB integration: implemented  
AI Engine image/video recognition: implemented  
Live surveillance camera management: implemented  
Smart per-camera person tracking: implemented  
Production hardening: partially implemented and tracked in `ai-engine/TODO.md`
Media storage migration: Cloudinary integration implemented; credentials are required in `backend/.env`

## Repository structure

| Directory/file | Responsibility |
|---|---|
| `frontend/` | React 19 + Vite + TypeScript officer and public interfaces |
| `backend/` | FastAPI API, authentication, business services, repositories, uploads, surveillance orchestration |
| `ai-engine/` | MediaPipe detection, ArcFace embeddings, FAISS search, tracking, recognition APIs |
| `database/` | MongoDB initialization, indexes, and seed scripts |
| `storage/` | Legacy compatibility area; new uploaded media is stored in Cloudinary |
| `package.json` | Root command for starting frontend, backend, and AI Engine together |
| `.vscode/settings.json` | Disables persistent terminal session revival |

## How to run

Start MongoDB first, then run from the repository root:

```powershell
npm run dev
```

Services:

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- Backend Swagger: `http://localhost:8000/docs`
- AI Engine: `http://localhost:8010`
- AI Engine Swagger: `http://localhost:8010/docs`
- MongoDB: `mongodb://localhost:27017`

Stop the development stack in the terminal with `Ctrl+C`. Do not start another detached/background copy of the stack, because multiple reload supervisors can cause stale-process and port conflicts.

## Frontend status

Implemented frontend areas:

- Public landing page and India-focused content
- Public sighting report flow
- Image/video upload flow
- Submission success state
- Officer login presentation and demo navigation
- Officer dashboard and command centre
- Missing-person case registration
- Cases list and case details
- AI matches and match details
- CCTV upload
- Live surveillance workspace
- Camera management controls
- Notifications
- Analytics
- Profile/preferences
- India-focused GIS map intelligence
- Responsive sidebar and mobile drawer
- Route-level 404 page

Important routes:

- `/`
- `/report-sighting`
- `/officer/login`
- `/officer/dashboard`
- `/officer/cases`
- `/officer/register`
- `/officer/matches`
- `/officer/cctv`
- `/officer/surveillance`
- `/officer/map`
- `/officer/analytics`
- `/officer/notifications`
- `/officer/profile`

The frontend uses Axios through `frontend/src/services/api.ts`. Officer API requests include the JWT stored in `localStorage` under `facelink_access_token`.

## Backend status

Media storage:

- Incoming reference images, public sightings, and CCTV media are validated and uploaded through the reusable `CloudinaryService`.
- Cloudinary assets are organized under `facelink/missing-persons`, `facelink/public-sightings`, and `facelink/videos`.
- MongoDB media records contain `secure_url`, `public_id`, `resource_type`, checksum, size, and timestamp metadata.
- AI recognition downloads Cloudinary media URLs before sending bytes to the AI Engine.
- Missing-person deletion removes associated Cloudinary reference assets before deleting the MongoDB case.
- Surveillance detection screenshots are uploaded to Cloudinary and their secure URLs are stored in detection history.
- Set `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET` in `backend/.env`; uploads return a clear 503 response when configuration is missing.
- Backend now has one active configuration file, `backend/.env`, containing the local Cloudinary credentials.
- Confirmed Cloudinary credentials load successfully from `backend/.env`; backend settings, compilation, and OpenAPI generation pass.
- Restarted the local stack after clearing an orphaned backend reload process; frontend, backend, and AI Engine are currently listening on ports 3000, 8000, and 8010.
- Replaced placeholder sample officer bcrypt hashes with a working local demo credential so protected API workflows can be tested after reseeding MongoDB.
- Cloudinary SDK is installed and the current Cloud Name is `ogcxp7sy`; upload workflows remain blocked by Cloudinary API-key permissions, not by the Cloud Name.
- Audited `backend/.env`: Cloud Name, API key, API secret, and folder keys are present, but the Cloud Name value is not accepted by Cloudinary. No secret values are written to this status file.
- Rechecked after the update: the workspace loads `CLOUDINARY_CLOUD_NAME=ogcxp7sy` successfully.
- Updated Cloud Name to `ogcxp7sy`; Cloudinary `ping` succeeds, but upload testing returns `Request forbidden due to missing permissions (actions=["create"])`. The configured API key needs upload/create permission or must be replaced with a Cloudinary Product Environment key that has it.
- After updating the matching API key and secret, Cloudinary authentication, upload, and cleanup all pass successfully.
- Fixed backend configuration loading so `backend/.env` is resolved from the backend source location even when Uvicorn is launched from the repository root; exact registration API testing had previously returned “Cloudinary is not configured” because of the working-directory mismatch.
- Verified the complete registration API flow with the updated configuration: authenticated multipart registration returned HTTP 201, uploaded the reference image to Cloudinary, and supervisor cleanup removed the test case and asset.
- Verified fresh officer login and `/auth/me` return HTTP 200; frontend now clears both stale tokens and redirects officer pages to login when the API returns HTTP 401.
- Updated browser registration to send explicit multipart headers and display FastAPI validation details instead of masking structured errors with a generic message.
- Improved dashboard card spacing and alignment: recent-case cards now have consistent internal padding, headings wrap safely, table spacing is balanced, and dashboard sections keep uniform vertical rhythm across responsive widths.
- Extended the shared spacing system across all officer workspace pages, including cases, matches, notifications, analytics, CCTV, surveillance, profile, registration, and detail views, with mobile-specific card gutters.
- Improved surveillance camera registration feedback: webcam/USB/IP/RTSP save and start failures are now displayed instead of being silently ignored, and camera submission is guarded against duplicate clicks.
- Verified authenticated webcam registration with source `0` returns HTTP 201; added a pre-submit officer-session check so missing login is reported clearly. Removed the temporary API test camera after verification.
- Added frontend refresh-token retry for expired access tokens and clearer 401 messaging for camera registration.
- Confirmed the camera API remains healthy with source `0`; frontend camera errors now distinguish expired sessions, HTTP failures, and backend/network availability instead of reporting an incorrect camera-detail error.
- Simplified camera setup with valid `Laptop Webcam` / `webcam` / `0` defaults and exposed field-level HTTP 422 validation details.
- Kept the surveillance interface focused on backend camera controls only: Start, Stop, Reconnect, and Delete. Windows DirectShow fallback remains enabled for source `0`.
- Diagnosed case `FL-1181ADF0`: its reference image was rejected by the AI quality gate (`Reference face 1 is too small or blurred`), leaving the case with no embedding and the FAISS index at zero vectors. Added persisted AI indexing status/error and a `POST /api/v1/cases/{case_id}/reindex` retry endpoint.
- Added protected camera deletion: the workflow stops active processing, removes the camera and its track history, and exposes a confirmation-backed Delete camera action in the officer workspace.
- Removed mock case records from the active officer case workflow: dashboard metrics/status/recent cases, case list, and case details now use API/MongoDB data only and show honest empty states when no records exist.
- Removed the inaccurate Portland PD / “Missing persons unit” workspace switch from the officer sidebar.
- Restarted the stopped Vite frontend; localhost ports 3000, 8000, and 8010 are listening, and `http://localhost:3000` returns HTTP 200.
- The provided API secret was exposed in chat; rotate it in Cloudinary after this local verification and update `backend/.env` with the replacement.

Implemented API groups:

- `/api/v1/auth` — login, refresh, current officer
- `/api/v1/officers` — officer profile and role-protected operations
- `/api/v1/cases` — missing-person CRUD, status changes, reference-image registration
- `/api/v1/sightings` — public/officer sighting creation and listing
- `/api/v1/matches` — match listing, details, and officer decisions
- `/api/v1/notifications` — listing, unread count, and read state
- `/api/v1/analytics` — dashboard aggregates
- `/api/v1/maps` — GeoJSON map layers for cases, sightings, matches, and cameras
- `/api/v1/cctv` — CCTV upload and background recognition
- `/api/v1/surveillance` — camera management, live processing, detection history, track history, settings, and review actions

Architecture:

```text
FastAPI routes
    -> service layer
        -> repository layer
            -> MongoDB
```

The backend uses async Motor access, JWT authentication, bcrypt password verification, Pydantic v2 validation, structured logging, CORS, upload validation, and centralized exception handling.

## AI Engine status

Implemented pipeline:

```text
MediaPipe/OpenCV detection
    -> quality assessment
        -> face alignment
            -> ArcFace 512-dimensional embedding
                -> FAISS cosine search
                    -> confidence-banded match result
```

Implemented improvements:

- Face size, blur, brightness, and contrast quality scoring
- Configurable quality thresholds
- Maximum faces per frame protection
- Persistent FAISS index and metadata
- Index health and backup helpers
- Runtime metrics and `/metrics`
- Per-camera ByteTrack-compatible tracking
- Stable Track IDs
- Track states: tracked, searching, lost, re-identifying, offline
- Recognition gating for new or degraded tracks
- Per-camera tracking reset
- Multi-face support up to configured limits
- AI Engine tracked endpoint: `POST /v1/recognize/tracked/{camera_id}`
- Tracking reset endpoint: `POST /v1/tracking/{camera_id}/reset`
- Image recognition endpoint: `POST /v1/recognize/image`
- Video recognition endpoint: `POST /v1/recognize/video`
- Reference registration endpoint: `POST /v1/persons/{person_id}/references`

The tracking implementation is dependency-light and ByteTrack-compatible. It is designed so DeepSORT or another tracker can replace it through the tracker interface later.

## Live surveillance behavior

Camera lifecycle:

1. Officer registers a camera source.
2. Officer starts the camera.
3. Backend captures frames asynchronously.
4. Configured frame skipping reduces unnecessary work.
5. AI Engine detects faces and updates the per-camera tracker.
6. ArcFace/FAISS runs for new, recovered, unknown, or degraded tracks.
7. A first identification creates a detection record and notification.
8. Repeated alerts are suppressed by camera/person cooldown.
9. Track history is persisted in MongoDB.

Surveillance API examples:

- `GET /api/v1/surveillance/cameras`
- `POST /api/v1/surveillance/cameras`
- `POST /api/v1/surveillance/cameras/{camera_id}/start`
- `POST /api/v1/surveillance/cameras/{camera_id}/stop`
- `POST /api/v1/surveillance/cameras/{camera_id}/reconnect`
- `GET /api/v1/surveillance/detections`
- `GET /api/v1/surveillance/tracks`
- `PATCH /api/v1/surveillance/detections/{detection_id}`
- `GET/PATCH /api/v1/surveillance/settings`

MongoDB collections used by surveillance:

- `cameras`
- `surveillance_detections`
- `surveillance_tracks`
- `notifications`

Detection screenshots are uploaded to Cloudinary; binary frames are not stored in MongoDB.

## Configuration highlights

Backend configuration is loaded from `backend/.env` when present, otherwise development defaults apply.

Important backend variables:

```env
MONGODB_URI=mongodb://localhost:27017
MONGODB_DATABASE=facelink
AI_ENGINE_URL=http://localhost:8010
JWT_SECRET_KEY=use-a-long-random-secret
ALLOWED_ORIGINS=http://localhost:3000
SURVEILLANCE_RECOGNITION_THRESHOLD=0.70
SURVEILLANCE_FRAME_SKIP=5
SURVEILLANCE_ALERT_COOLDOWN_SECONDS=60
SURVEILLANCE_MAX_FACES_PER_FRAME=5
SURVEILLANCE_MAX_CONCURRENT_CAMERAS=4
SURVEILLANCE_DETECTION_RETENTION_DAYS=30
```

Important AI Engine variables are documented in `ai-engine/README.md` and include model paths, FAISS paths, recognition threshold, quality thresholds, tracking thresholds, and service authentication.

## Verification status

The following checks have passed during the latest implementation work:

- AI Engine tests: `8 passed`
- Backend and AI Engine Python compilation
- Backend import and route registration
- Frontend TypeScript/Vite production build
- Frontend lint
- Local service port checks after clean restart
- Cloudinary migration backend compilation and OpenAPI route verification
- Frontend lint and production build after the storage integration

The Vite build still reports a bundle-size warning caused primarily by Leaflet and related map dependencies. It is a warning, not a build failure.

## Known limitations

## Latest completed work

- The live-surveillance page now renders an authenticated preview from the backend camera worker, using the exact frames processed by AI. This avoids browser webcam permission/device-lock conflicts and works consistently for managed laptop, USB, IP, and RTSP cameras.
- Verified the authenticated webcam snapshot endpoint returns an HTTP 200 JPEG from the active laptop camera after reconnecting its worker.
- Improved AI reference-photo enrollment for compressed/older photographs: enrollment now has a controlled, separate quality policy while live camera matching retains strict frame-quality and confidence checks. Landmark-aligned face crops now go directly to ArcFace instead of being detected a second time, and reindexing safely replaces a person's previous vectors instead of duplicating them. Candidate retrieval and surveillance alert thresholds are separated (0.45 and 0.48 respectively), and active tracks are re-identified every 10 frames so a near-threshold first observation can be promoted safely on later frames.
- Aligned the runtime surveillance-settings validation with the calibrated officer-review threshold, so the active worker can apply the same threshold as the configured backend default.
- Verified end-to-end live identification: the laptop webcam created an unreviewed detection for `Prakhar Kumar` against case `FL-1181ADF0`, including a Cloudinary-stored evidence screenshot. Camera processing errors now retain a bounded diagnostic message in camera status instead of silently masking the root cause.
- Reindexed the two existing registered cases successfully; the persistent AI index now contains two embeddings. The laptop webcam was reconnected and verified online with a healthy live processing loop.
- Case details now load connected reference photographs from each API case record and render them as responsive, officer-viewable image cards with secure links; the empty state is shown only when no photographs are attached.
- Missing-person registration now uses controlled multi-step form state instead of placeholder fields.
- Registration validates required person, guardian, last-seen, and reference-photo data before submission.
- Frontend sends registration data and multiple images as multipart form data to `POST /api/v1/cases/with-images`.
- Backend validates the JSON payload, uploads reference photographs to Cloudinary, and passes their secure URLs to the AI engine for indexing.
- Registration failures are shown to the officer; the success screen appears only after the API creates the case.

- Browser-native RTSP preview requires a WebRTC or MJPEG adapter; browsers cannot directly render RTSP URLs.
- The current tracker is ByteTrack-compatible and IoU-based, not a full external ByteTrack/DeepSORT model implementation.
- GPU provider selection and CPU/GPU benchmarking are not yet implemented.
- A calibrated face-recognition validation dataset is not included.
- Cross-camera identity tracking and person re-identification are future production work.
- Durable queue/process supervision is not yet implemented; current camera tasks are process-local.
- Embedding encryption, key rotation, signed model assets, and model rollback are future security work.
- Officer routes intentionally remain accessible through demo navigation; authentication behavior exists in the API layer.

## Continuation rules for another AI

Before changing code:

1. Read this file, `README.md`, and `ai-engine/TODO.md`.
2. Preserve the API → service → repository architecture.
3. Do not store binary images, videos, or embeddings directly in MongoDB.
4. Keep all recognition decisions officer-verifiable; never auto-confirm a missing-person match.
5. Keep camera sessions isolated by `camera_id`.
6. Run AI tests, Python compilation, frontend lint, and frontend build after changes.
7. Check for duplicate local dev processes before diagnosing API route errors.
8. Update this file and `ai-engine/TODO.md` whenever a major module or integration changes.
9. Treat `PROJECT_STATUS.md` as a living handoff: after every implementation, bug fix, migration, test run, or configuration change, update the latest work, verification status, and known limitations sections.

## Primary documentation

- Root overview: `README.md`
- This handoff: `PROJECT_STATUS.md`
- Backend documentation: `backend/README.md`
- AI Engine documentation: `ai-engine/README.md`
- AI Engine roadmap: `ai-engine/TODO.md`
