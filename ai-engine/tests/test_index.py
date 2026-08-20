"""Pure CPU tests for the vector index and confidence policy."""

import numpy as np

from indexing.faiss_manager import VectorIndexManager


def test_index_returns_cosine_match(tmp_path):
    index = VectorIndexManager(tmp_path / "index", tmp_path / "metadata.json", dimension=3)
    index.add("embedding-1", np.array([1, 0, 0]), {"person_id": "person-1"})
    results = index.search(np.array([1, 0, 0]), top_k=5, threshold=0.7)
    assert results[0].person_id == "person-1"
    assert results[0].confidence_band == "very_high"


def test_index_batch_search_and_health(tmp_path):
    index = VectorIndexManager(tmp_path / "index", tmp_path / "metadata.json", dimension=3)
    index.add("embedding-1", np.array([1, 0, 0]), {"person_id": "person-1"})
    batch = index.search_many([np.array([1, 0, 0]), np.array([0, 1, 0])], top_k=1, threshold=0.7)
    assert batch[0][0].person_id == "person-1"
    assert batch[1] == []
    assert index.health()["size"] == 1
