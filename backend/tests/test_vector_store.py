import pytest

pytest.importorskip("faiss")

from app.services.vector_store import FaissVectorStore


def test_faiss_add_search_filter_restart_and_remove(tmp_path) -> None:
    path = tmp_path / "index.faiss"
    store = FaissVectorStore(path, dimension=3)
    store.add([10, 20, 30], [[1, 0, 0], [0, 1, 0], [0.9, 0.1, 0]])

    hits = store.search([1, 0, 0], limit=2)
    assert [hit.vector_id for hit in hits] == [10, 30]
    filtered = store.search([1, 0, 0], limit=5, allowed_vector_ids={20, 30})
    assert [hit.vector_id for hit in filtered] == [30, 20]

    reloaded = FaissVectorStore(path, dimension=3)
    assert reloaded.vector_ids() == {10, 20, 30}
    removed = reloaded.remove([30])
    assert [vector_id for vector_id, _ in removed] == [30]
    assert reloaded.vector_ids() == {10, 20}
    assert reloaded.search([1, 0, 0], limit=5)[0].vector_id == 10


def test_faiss_rejects_wrong_dimensions(tmp_path) -> None:
    store = FaissVectorStore(tmp_path / "index.faiss", dimension=3)
    with pytest.raises(ValueError, match="shape"):
        store.add([1], [[1, 0]])


def test_faiss_upserts_vector_ids_without_duplicate_entries(tmp_path) -> None:
    store = FaissVectorStore(tmp_path / "index.faiss", dimension=3)
    store.add([5], [[1, 0, 0]])
    store.add([5], [[0, 1, 0]])
    assert store.vector_ids() == {5}
    assert store.search([0, 1, 0], limit=1)[0].vector_id == 5
