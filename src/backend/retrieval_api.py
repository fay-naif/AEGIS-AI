"""Lazily initialize optional Chroma-backed retrieval for the local UI."""

import importlib.util
from threading import Lock
from .knowledge import DATA
from .generation import GenerationError

_lock = Lock()
_instances = {}


def neural_status():
    return all(
        importlib.util.find_spec(p) is not None
        for p in ("numpy", "sentence_transformers", "chromadb")
    )


def get_index(neural=True):
    with _lock:
        if neural not in _instances:
            if neural and not neural_status():
                raise GenerationError(503, "Install requirements-rag.txt, then restart the server.")
            try:
                from src.rag.retrieval import ReferenceIndex

                _instances[neural] = ReferenceIndex(DATA["docs"], neural=neural)
            except Exception as exc:
                # Never silently label a statistical fallback as a neural retrieval result.
                raise GenerationError(
                    503,
                    "Index initialization failed. Check dependencies and internet/model access.",
                ) from exc
        return _instances[neural]


def retrieve_request(p):
    if not isinstance(p, dict) or not isinstance(p.get("query"), str) or not p["query"].strip():
        raise GenerationError(400, "Enter a query.")
    return get_index(neural=True).retrieve(p["query"], p.get("mode", "advanced"), p.get("k", 3))


def benchmark_request():
    from src.rag.evaluation import evaluate

    idx = get_index(neural=True)
    rows, details = evaluate(idx, DATA["tests"])
    return {"backend": idx.backend, "metrics": rows, "details": details}
