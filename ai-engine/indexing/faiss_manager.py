"""Persistent cosine-similarity index with FAISS and NumPy CPU backends."""

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any

import numpy as np

from core.errors import IndexUnavailableError
from core.types import MatchResult
from preprocessing.image import normalize_embedding


class VectorIndexManager:
    """Own the vector index and metadata; MongoDB never stores the vectors."""

    def __init__(self, index_path: Path, metadata_path: Path, dimension: int = 512) -> None:
        self.index_path, self.metadata_path, self.dimension = index_path, metadata_path, dimension
        self._lock = RLock()
        self._vectors: dict[str, np.ndarray] = {}
        self._metadata: dict[str, dict[str, Any]] = {}
        self._faiss: Any = None
        try:
            import faiss

            self._faiss = faiss
        except ImportError:
            pass
        self.load()

    @property
    def size(self) -> int:
        """Number of indexed embeddings."""

        return len(self._vectors)

    def add(self, embedding_id: str, vector: np.ndarray, metadata: dict[str, Any]) -> None:
        """Insert or replace one normalized embedding and persist it."""

        value = normalize_embedding(vector)
        if value.size != self.dimension:
            raise ValueError(f"Expected {self.dimension}-dimensional embedding")
        with self._lock:
            self._vectors[embedding_id] = value
            self._metadata[embedding_id] = {**metadata, "embedding_id": embedding_id}
            self.save()

    def delete_person(self, person_id: str) -> int:
        """Remove all embeddings belonging to a person."""

        with self._lock:
            ids = [key for key, item in self._metadata.items() if item.get("person_id") == person_id]
            for key in ids:
                self._vectors.pop(key, None); self._metadata.pop(key, None)
            self.save()
            return len(ids)

    def rebuild(self) -> None:
        """Rebuild and persist the index from the in-memory canonical vectors."""

        self.save()

    def search(self, vector: np.ndarray, top_k: int, threshold: float) -> list[MatchResult]:
        """Return top matches above the configured cosine threshold."""

        if not self._vectors:
            raise IndexUnavailableError("No face embeddings are indexed")
        query = normalize_embedding(vector)
        with self._lock:
            ids = list(self._vectors)
            matrix = np.vstack([self._vectors[key] for key in ids])
            if self._faiss is not None:
                index = self._faiss.IndexFlatIP(self.dimension)
                index.add(matrix.astype(np.float32))
                distances, positions = index.search(query.reshape(1, -1).astype(np.float32), min(top_k, len(ids)))
                order = positions[0]
                score_values = distances[0]
            else:
                score_values = matrix @ query
                order = np.argsort(-score_values)[:top_k]
        results: list[MatchResult] = []
        for rank, position in enumerate(order):
            if int(position) < 0:
                continue
            score = float(score_values[rank] if self._faiss is not None else score_values[position])
            if score < threshold:
                continue
            metadata = self._metadata[ids[position]]
            results.append(MatchResult(ids[position], str(metadata.get("person_id", "")), score, score, confidence_band(score), 1 - score, metadata))
        return results

    def search_many(self, vectors: list[np.ndarray], top_k: int, threshold: float) -> list[list[MatchResult]]:
        """Search a batch of normalized vectors while preserving input order."""

        return [self.search(vector, top_k, threshold) for vector in vectors]

    def health(self) -> dict[str, object]:
        """Return index integrity and persistence information for monitoring."""

        vector_path = self.index_path.with_suffix(".npz")
        return {
            "size": self.size,
            "dimension": self.dimension,
            "faiss_available": self._faiss is not None,
            "vector_file": str(vector_path),
            "metadata_file": str(self.metadata_path),
            "vector_file_exists": vector_path.exists(),
            "metadata_file_exists": self.metadata_path.exists(),
            "metadata_count": len(self._metadata),
        }

    def backup(self, destination: Path | None = None) -> Path:
        """Create a timestamped backup of the canonical vector files."""

        target = destination or self.index_path.parent / f"backup-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
        target.mkdir(parents=True, exist_ok=True)
        for source in (self.index_path.with_suffix(".npz"), self.metadata_path):
            if source.exists():
                shutil.copy2(source, target / source.name)
        return target

    def save(self) -> None:
        """Persist vectors as an index file and metadata as JSON."""

        self.index_path.parent.mkdir(parents=True, exist_ok=True); self.metadata_path.parent.mkdir(parents=True, exist_ok=True)
        ids = list(self._vectors)
        np.savez(self.index_path.with_suffix(".npz"), ids=np.array(ids), vectors=np.vstack([self._vectors[key] for key in ids]) if ids else np.empty((0, self.dimension), dtype=np.float32))
        self.metadata_path.write_text(json.dumps(self._metadata, indent=2, default=str), encoding="utf-8")

    def load(self) -> None:
        """Load the canonical NumPy/JSON representation if present."""

        vector_path = self.index_path.with_suffix(".npz")
        if not vector_path.exists() or not self.metadata_path.exists():
            return
        payload = np.load(vector_path, allow_pickle=False)
        ids = [str(value) for value in payload["ids"].tolist()]
        vectors = payload["vectors"]
        self._vectors = {key: normalize_embedding(vectors[index]) for index, key in enumerate(ids)}
        self._metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))


def confidence_band(score: float) -> str:
    """Map cosine similarity to the product's explainable confidence band."""

    if score >= 0.90:
        return "very_high"
    if score >= 0.80:
        return "high"
    if score >= 0.70:
        return "medium"
    return "low"
