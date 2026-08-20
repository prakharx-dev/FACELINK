# FaceLink

FaceLink is an AI-assisted missing-person identification platform. It combines officer case management, public sighting reports, CCTV/video processing, live surveillance, facial embeddings, and human officer verification.

## Repository layout

| Directory | Purpose |
| --- | --- |
| `frontend/` | React 19 + TypeScript + Vite application |
| `backend/` | FastAPI API, authentication, MongoDB repositories, and business services |
| `ai-engine/` | MediaPipe detection, face alignment, ArcFace embeddings, FAISS search, and media recognition |
| `database/` | MongoDB schema documentation, indexes, sample data, and initialization scripts |
| `storage/` | Local runtime uploads; binary media is never stored in MongoDB |

## Local services

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- Backend Swagger: `http://localhost:8000/docs`
- AI Engine: `http://localhost:8010`
- AI Engine Swagger: `http://localhost:8010/docs`
- MongoDB: `mongodb://localhost:27017`

## Quick start

Start MongoDB first, then initialize the database:

```powershell
python database/scripts/init_database.py
python database/scripts/create_indexes.py
python database/scripts/seed_database.py
```

Start the backend from the repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
cd ..
uvicorn app.main:app --app-dir backend --reload --host localhost --port 8000
```

Start the AI Engine in a second terminal:

```powershell
cd ai-engine
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --host localhost --port 8010
```

Start the frontend in a third terminal:

```powershell
cd frontend
npm install
npm run dev -- --host localhost
```

## Service authentication

Use the same key in `backend/.env` and `ai-engine/.env`:

```env
AI_ENGINE_API_KEY=replace-with-a-long-random-key
SERVICE_API_KEY=replace-with-a-long-random-key
```

Production environments must also use a JWT secret of at least 32 characters.

## Verification

```powershell
cd ai-engine
$env:PYTHONPATH = "."
python -m pytest -q

cd ..\frontend
npm run build
npm run lint
```

AI recognition requires the InsightFace ArcFace model assets. AI suggestions are never the final case decision; an authorized officer must verify matches.

