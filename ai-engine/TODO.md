# AI Engine Improvement TODO

Last reviewed: 4 August 2026  
Status: Core recognition and live-surveillance improvements complete; production hardening remains.

## Completed in this iteration

- [x] Add structured face-quality scoring for size, sharpness, brightness, and contrast.
- [x] Add configurable quality thresholds and max-faces protection.
- [x] Add batch-oriented embedding and vector search helpers.
- [x] Add lightweight IoU tracking for live streams to reduce repeated recognition work.
- [x] Add a ByteTrack-compatible two-stage tracker interface with per-camera sessions.
- [x] Return explicit tracked, searching, lost, and re-identifying states.
- [x] Persist per-camera track history through the backend surveillance module.
- [x] Re-identify recovered tracks and prevent duplicate active-track alerts.
- [x] Expose tracked-frame and track-history APIs to the officer workspace.
- [x] Add engine runtime metrics and health details.
- [x] Add FAISS/index backup and integrity information.
- [x] Add model/index version information to health output.
- [x] Add configurable detection retention guidance; backend cleanup removes expired screenshots and records.
- [x] Add tests for quality scoring, batch search, tracking, and health metrics.

## Follow-up production work

### Priority 1 — production operations

- [ ] Move stream workers to a durable queue or dedicated process supervisor.
- [x] Add camera-worker restart policies and back-pressure handling.
- [ ] Add structured logs, OpenTelemetry traces, and alerting for AI/index failures.

Local implementation note: camera workers now retry failed captures with a bounded restart
policy, recognition runs in a bounded background task, and slow AI work no longer blocks
frame capture. Durable supervision, distributed queues, tracing, and alerting remain
deployment-level work rather than local application TODOs.

### Priority 2 — accuracy and performance

- [ ] Add GPU provider selection and benchmark CPU/GPU latency.
- [ ] Add a calibrated validation set for threshold selection and false-positive monitoring.
- [ ] Add true model-level batch inference and benchmark five-face frames.
- [ ] Add cross-camera identity tracking and person re-identification.

### Priority 3 — product delivery and security

- [ ] Add WebRTC/MJPEG output for browser-native live camera previews.
- [ ] Add model registry, signed model assets, and rollback support.
- [ ] Add encrypted embedding storage and key rotation.
- [ ] Add configurable screenshot redaction and officer audit exports.

## Acceptance checklist

- [x] All registered reference embeddings remain searchable through the same FAISS index.
- [x] A frame can process at most the configured number of faces.
- [x] Poor-quality faces are reported with a reason and are not embedded.
- [x] Live tracking suppresses redundant embedding calls for the same face track.
- [x] Health exposes index size, model name, processed frames, matches, and latency.
- [x] Tests pass without requiring a camera, GPU, or external network service.

## Verification commands

```powershell
cd ai-engine
$env:PYTHONPATH = "."
python -m pytest -q
python -m compileall -q .
```
