# FaceLink Backend

FastAPI service implementing authentication, case management, sightings, matches, notifications, analytics, maps, CCTV uploads, and surveillance status. The code follows API → service → repository → MongoDB separation.

## Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Create `backend/.env` and add the required local settings and secrets.
```

Required local services:

- MongoDB at `mongodb://localhost:27017`
- AI Engine at `http://localhost:8010`

Configure the shared AI service key in `.env`:

```env
AI_ENGINE_URL=http://localhost:8010
AI_ENGINE_API_KEY=replace-with-a-long-random-key
JWT_SECRET_KEY=replace-with-at-least-32-random-characters
```

The local sample officers use the demo password `FaceLink@Demo2026!`. Change it before any non-demo deployment.

Initialize MongoDB from the repository root:

```powershell
python database/scripts/init_database.py
python database/scripts/create_indexes.py
python database/scripts/seed_database.py
```

## Run

From the repository root:

```powershell
uvicorn app.main:app --app-dir backend --reload --host localhost --port 8000
```

Open [Swagger](http://localhost:8000/docs) or [ReDoc](http://localhost:8000/redoc).

## API groups

- `/api/v1/auth` — JWT login, refresh, and current officer.
- `/api/v1/officers` — officer profile and supervisor-only officer listing.
- `/api/v1/cases` — missing-person CRUD and status changes.
- `/api/v1/sightings` — public/officer multipart sighting submissions.
- `/api/v1/matches` — AI match listing, detail, and officer decisions.
- `/api/v1/notifications` — alerts, read state, and unread count.
- `/api/v1/analytics` — dashboard aggregates.
- `/api/v1/maps` — case and sighting markers.
- `/api/v1/cctv` — CCTV video uploads.
- `/api/v1/surveillance` — configured camera status.

Sighting and CCTV AI recognition runs as a background task after the upload response. The current background mechanism is process-local; use a durable queue before production scale-out.

## Security and storage

- Passwords are bcrypt-hashed.
- Access and refresh tokens use JWT.
- Production rejects weak/default JWT secrets.
- Upload MIME types, extensions, and sizes are validated.
- CORS is restricted by `ALLOWED_ORIGINS`.
- Uploaded media is stored in Cloudinary under `facelink/missing-persons`, `facelink/public-sightings`, and `facelink/videos`; MongoDB stores secure URLs and asset metadata only.
- Configure `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET` in `.env` before using upload workflows.

## Live surveillance

The `/api/v1/surveillance` module manages webcam, USB, Android IP camera, and RTSP sources. Active cameras run independently, sample every configured Nth frame, search the shared FAISS index through the AI Engine, and create cooldown-protected alerts in MongoDB. Detection history is stored in `surveillance_detections`; evidence screenshots are uploaded to Cloudinary.
