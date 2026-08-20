"""Singleton ArcFace adapter using InsightFace when model assets are installed."""

import numpy as np

from config.settings import Settings
from core.errors import ModelLoadError
from preprocessing.image import normalize_embedding


class ArcFaceEmbedder:
    """Load InsightFace once and produce normalized 512-dimensional embeddings."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        try:
            from insightface.app import FaceAnalysis

            self._app = FaceAnalysis(name=settings.model_name, root=str(settings.model_root), providers=["CPUExecutionProvider"])
            self._app.prepare(ctx_id=0, det_size=(640, 640))
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            raise ModelLoadError("ArcFace requires InsightFace model assets and ONNX Runtime") from exc

    def embed(self, aligned_face: np.ndarray) -> np.ndarray:
        """Generate a normalized 512-dimensional ArcFace vector."""

        # ``aligned_face`` is already a landmark-normalized 112x112 crop. Calling
        # FaceAnalysis.get() here incorrectly runs face detection a second time on
        # that crop, which can reject otherwise valid reference photographs.
        recognition = self._app.models.get("recognition")
        embedding = recognition.get_feat(aligned_face) if recognition is not None else None
        if embedding is None or np.asarray(embedding).size != 512:
            raise ValueError("ArcFace returned an invalid embedding")
        return normalize_embedding(np.asarray(embedding, dtype=np.float32))

    def embed_many(self, aligned_faces: list[np.ndarray]) -> list[np.ndarray]:
        """Embed a group of aligned faces through the shared model instance."""

        return [self.embed(face) for face in aligned_faces]
