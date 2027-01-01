import functools
import os
from pathlib import Path
from collections.abc import Callable
import torch
import numpy as np
from sentence_transformers import SentenceTransformer

from .models import PluginIn, SearchItem, SearchPage, TaskIn
from .storage import TaskStorage

DEFAULT_MODEL_NAME = "BAAI/bge-m3"


def _resolve_model_path() -> str:
    local_override = os.getenv("BGE_M3_MODEL_PATH")
    if local_override:
        return str(Path(local_override).expanduser())

    custom_model = os.getenv("BGE_M3_MODEL")
    if custom_model:
        return custom_model

    bundled_model = Path(__file__).resolve().parent / "bge_m3_model"
    if bundled_model.is_dir():
        return str(bundled_model)

    return DEFAULT_MODEL_NAME


@functools.lru_cache(maxsize=1)
def _load_model() -> SentenceTransformer:
    model_id = _resolve_model_path()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dim = int(os.getenv("EMBEDDING_DIM", "1024"))
    if dim != 1024:
        raise ValueError("EMBEDDING_DIM must match the database schema vector(1024)")
    model = SentenceTransformer(model_id, device=device)
    actual = model.get_sentence_embedding_dimension()
    if actual != dim:
        raise ValueError(f"Model produces {actual} dimensions, expected {dim}")
    return model


def warmup_model() -> SentenceTransformer:
    return _load_model()


def encode_text(text: str) -> np.ndarray:
    embedding = _load_model().encode(
        text, convert_to_numpy=True, normalize_embeddings=True
    )
    if embedding.ndim > 1:
        embedding = embedding[0]
    return embedding.astype(np.float32)

def search_page(
    query: str,
    page: int,
    size: int,
    search: Callable[[np.ndarray, int, int], list[dict]],
) -> SearchPage:
    query = query.strip()
    rows = search(encode_text(query), size + 1, page * size) if query else []
    return SearchPage(
        items=[SearchItem(**row) for row in rows[:size]],
        page=page,
        has_previous=page > 0,
        has_next=len(rows) > size,
    )


class SemanticTaskSearchService:
    def __init__(self, storage: TaskStorage):
        self.storage = storage

    def bulk_index(self, tasks: list[TaskIn]) -> None:
        entries = []
        for task in tasks:
            text = "\n".join(filter(None, [task.name, task.description, task.category]))
            entries.append((task, encode_text(text)))
        self.storage.upsert_tasks(entries)

    def search(self, query: str, page: int, size: int) -> SearchPage:
        return search_page(query, page, size, self.storage.search_tasks)


class SemanticPluginSearchService:
    def __init__(self, storage: TaskStorage):
        self.storage = storage

    def bulk_index(self, plugins: list[PluginIn]) -> None:
        entries = []
        for plugin in plugins:
            fields = [
                plugin.name, plugin.description, plugin.category,
                plugin.graph_type, plugin.plugin_type,
            ]
            entries.append((plugin, encode_text("\n".join(filter(None, fields)))))
        self.storage.upsert_plugins(entries)

    def search(self, query: str, page: int, size: int) -> SearchPage:
        return search_page(query, page, size, self.storage.search_plugins)
