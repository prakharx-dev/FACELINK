# FaceLink

FaceLink is an AI-assisted platform for missing-person identification and investigation. It helps officers manage cases, review public sightings, detect possible matches from uploaded media, and monitor live surveillance feeds with human verification in the loop.

## Why FaceLink

The platform combines:

- officer case registration and management
- public sighting reports from citizens
- image and video upload processing
- AI-powered face detection and embedding generation
- FAISS-based similarity search across person records
- CCTV and live camera monitoring workflows
- notification, analytics, and map-based investigation views

AI suggestions are advisory only. Final decisions remain with an authorized officer.

## Architecture overview

```text
Frontend (React + Vite)
    -> FastAPI backend
        -> MongoDB
        -> AI Engine
            -> MediaPipe/OpenCV detection
            -> face alignment
            -> ArcFace embeddings
            -> FAISS similarity search
```

## Project structure

```text
FACELINK/
├── frontend/             # React 19 + TypeScript + Vite app
├── backend/              # FastAPI API, auth, services, MongoDB access
├── ai-engine/            # Face detection, embeddings, FAISS indexing, recognition
├── database/             # Schema docs, indexes, seed scripts, sample data
├── storage/              # Local uploads and runtime support files
├── package.json          # Root scripts to run the stack together
├── README.md             # Project overview and setup
├── PROJECT_STATUS.md     # Current project status and handoff notes
├── pytest.ini            # Root test configuration for Python imports
├── .gitignore            # Ignore secrets, caches, and generated artifacts
├── LICENSE               # Add before public distribution (not yet included)
└── .env.example          # Example environment template if present
```

## Prerequisites

Before running the app, install:

- Python 3.10+
- Node.js 18+
- MongoDB running locally on `mongodb://localhost:27017`
- Optional: Cloudinary credentials for media uploads

## Quick start

### 1) Start MongoDB

Make sure MongoDB is running locally before starting the services.

### 2) Initialize the database

```powershell
python database/scripts/init_database.py
python database/scripts/create_indexes.py
python database/scripts/seed_database.py
```

### 3) Start the backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
cd ..
uvicorn app.main:app --app-dir backend --reload --host localhost --port 8000
```

### 4) Start the AI engine

```powershell
cd ai-engine
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --host localhost --port 8010
```

### 5) Start the frontend

```powershell
cd frontend
npm install
npm run dev -- --host localhost
```

### 6) Run the full stack from the repo root

```powershell
npm run dev
```

## Local service URLs

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Backend Docs: http://localhost:8000/docs
- AI Engine: http://localhost:8010
- AI Engine Docs: http://localhost:8010/docs
- MongoDB: mongodb://localhost:27017

## Environment configuration

The backend and AI engine expect local environment files containing service secrets and keys.

Use the same key pattern in both configs:

```env
AI_ENGINE_API_KEY=replace-with-a-long-random-key
SERVICE_API_KEY=replace-with-a-long-random-key
```

For production, set a JWT secret of at least 32 characters.

Cloudinary upload support also requires:

```env
CLOUDINARY_CLOUD_NAME=your-cloud-name
CLOUDINARY_API_KEY=your-api-key
CLOUDINARY_API_SECRET=your-api-secret
```

> Keep secrets out of source control. Do not commit `.env` files.

## Verification

Run the repo-level Python checks:

```powershell
python -m pytest -q
```

Frontend build validation:

```powershell
cd frontend
npm run build
npm run lint
```

## Key capabilities

- officer dashboard and case management
- public sighting reports with media uploads
- AI match evaluation across missing persons and sightings
- surveillance camera lifecycle controls
- detection history and track review
- map-based investigation and analytics
- file/media validation and secure storage integration

## Notes

- AI recognition relies on InsightFace ArcFace model assets.
- Matching is a decision support tool, not an autonomous case resolution system.
- Sensitive credentials and local runtime files should remain outside the repository or in ignored environment files.

## License

This project is currently intended for local development and internal evaluation. Add an explicit license file before public or commercial distribution.
