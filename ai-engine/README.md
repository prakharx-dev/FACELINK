# FaceLink AI Engine

The AI Engine is an independent Python service for face detection, alignment, ArcFace embeddings, vector search, image recognition, CCTV/video processing, and webcam/IP/RTSP surveillance.

Reference-photo enrollment uses a controlled, more tolerant quality gate for compressed family or ID photographs. Landmark-aligned crops are passed directly to ArcFace for embedding, rather than being face-detected again. Live camera matching continues to use the stricter real-time quality checks and configured confidence threshold. Re-enrolling a case replaces its previous embeddings rather than duplicating them.

## Pipeline

1. MediaPipe detects one or more faces.
2. Faces are quality-checked and aligned to ArcFace input geometry.
3. InsightFace generates normalized 512-dimensional embeddings.
4. FAISS performs cosine-similarity search on CPU.
5. Results are filtered by configurable confidence thresholds and returned to the backend.

The engine loads detector, embedding, and index components once per process. MongoDB is not used for binary data or vectors; only embedding IDs and metadata are stored outside the database.

## Setup and run

```powershell
cd ai-engine
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --host localhost --port 8010
```

Swagger is available at [http://localhost:8010/docs](http://localhost:8010/docs). The health endpoint is [http://localhost:8010/health](http://localhost:8010/health).

InsightFace and ONNX Runtime model assets are required for real embeddings. The engine refuses to create synthetic embeddings when ArcFace is unavailable. MediaPipe can fall back to OpenCV detection for local development.

## HTTP endpoints

- `GET /health` — model/index health and indexed embedding count.
- `POST /v1/persons/{person_id}/references` — register reference images.
- `POST /v1/recognize/image` — recognize faces in an image.
- `POST /v1/recognize/video` — sample and recognize a video.

Recognition and registration endpoints accept the `X-AI-Engine-Key` header when `SERVICE_API_KEY` is configured.

## Configuration

Important environment variables include:

```env
MODEL_NAME=buffalo_l
MODEL_ROOT=models
INDEX_PATH=storage/facelink.index
METADATA_PATH=storage/facelink.metadata.json
RECOGNITION_THRESHOLD=0.45
TRACKING_REIDENTIFICATION_INTERVAL_FRAMES=10
TOP_K=5
VIDEO_FRAME_STRIDE=15
QUALITY_MIN_BLUR_SCORE=35
QUALITY_MIN_BRIGHTNESS=25
QUALITY_MAX_BRIGHTNESS=235
QUALITY_MIN_CONTRAST=12
MAX_FACES_PER_FRAME=5
TRACKING_IOU_THRESHOLD=0.35
TRACKING_MAX_AGE_FRAMES=15
SERVICE_API_KEY=replace-with-a-long-random-key
```

`GET /health` includes model, FAISS integrity, index size, and runtime metrics. `GET /metrics` exposes processed frames, detected/rejected faces, returned matches, and average recognition latency. The engine supports timestamped index backups through `VectorIndexManager.backup()`.

The backend live-surveillance worker sends sampled camera frames to `/v1/recognize/image`. The same persistent FAISS index is searched for every frame, so every registered missing person is searchable without a separate watchlist.

For live tracking, the backend uses `/v1/recognize/tracked/{camera_id}`. Each camera has an independent ByteTrack-compatible session; ArcFace/FAISS runs for new or degraded tracks, while stable tracks retain their identity and bounding box. Tracking sessions can be reset through `/v1/tracking/{camera_id}/reset`.

## Tests

```powershell
$env:PYTHONPATH = "."
python -m pytest -q
```
