import os
import sys
from typing import Annotated
from pathlib import Path
import uvicorn
from psycopg.conninfo import make_conninfo
from fastapi import APIRouter, Depends, FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from semantic_search_api.auth import load_public_key, require_authenticated_user
from semantic_search_api.migrate import apply_migrations
from semantic_search_api.models import PluginIn, SearchPage, TaskIn
from semantic_search_api.semantic import (
    SemanticPluginSearchService,
    SemanticTaskSearchService,
    warmup_model,
)
from semantic_search_api.storage import TaskStorage

app = FastAPI(title=os.getenv("SEARCH_APP_NAME", "WiseTask Semantic Search API"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://wisetask.ru",
        "https://wisetask.ru:82",
        "https://wisetask.ru:82/graphql",
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:3150",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

database_url = os.getenv("DATABASE_URL") or make_conninfo(
    host=os.getenv("SEARCH_DB_HOST", "wise-task-db"),
    port=os.getenv("SEARCH_DB_PORT", "5432"),
    dbname=os.getenv("SEARCH_DB", "wise_task_search"),
    user=os.getenv("SEARCH_DB_USER", "wise_task_search"),
    password=os.environ["SEARCH_DB_PASSWORD"],
)
storage = TaskStorage(database_url)
semantic_service = SemanticTaskSearchService(storage)
plugin_semantic_service = SemanticPluginSearchService(storage)


@app.on_event("startup")
def initialize_service() -> None:
    load_public_key()
    apply_migrations(database_url)
    warmup_model()


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


api = APIRouter(prefix="/api/v1", dependencies=[Depends(require_authenticated_user)])

PageNumber = Annotated[int, Query(ge=0)]
PageSize = Annotated[int, Query(ge=1, le=50)]


@api.post("/task/bulk")
def bulk_index(tasks: list[TaskIn]) -> dict:
    semantic_service.bulk_index(tasks)
    return {"indexed": len(tasks)}


@api.get("/task", response_model=SearchPage)
def search_tasks(query: str, page: PageNumber = 0, size: PageSize = 10) -> SearchPage:
    return semantic_service.search(query, page, size)


@api.post("/plugin/bulk")
def bulk_index_plugins(plugins: list[PluginIn]) -> dict:
    plugin_semantic_service.bulk_index(plugins)
    return {"indexed": len(plugins)}


@api.get("/plugin", response_model=SearchPage)
def search_plugins(query: str, page: PageNumber = 0, size: PageSize = 10) -> SearchPage:
    return plugin_semantic_service.search(query, page, size)


app.include_router(api)


if __name__ == "__main__":
    uvicorn.run("semantic_search_api.main:app", host="0.0.0.0", port=int(os.getenv("SEARCH_PORT", "8005")))
