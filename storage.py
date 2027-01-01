from contextlib import contextmanager

import numpy as np
import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from .models import PluginIn, TaskIn


class TaskStorage:
    def __init__(self, database_url: str):
        self.database_url = database_url

    @contextmanager
    def _connect(self):
        with psycopg.connect(self.database_url, row_factory=dict_row) as conn:
            register_vector(conn)
            yield conn

    def upsert_tasks(self, tasks: list[tuple[TaskIn, np.ndarray]]) -> None:
        if not tasks:
            return

        with self._connect() as conn, conn.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO tasks (id, name, description, category, embedding)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    name = EXCLUDED.name,
                    description = EXCLUDED.description,
                    category = EXCLUDED.category,
                    embedding = EXCLUDED.embedding
                """,
                [(task.id, task.name, task.description, task.category, embedding)
                 for task, embedding in tasks],
            )

    def upsert_plugins(self, plugins: list[tuple[PluginIn, np.ndarray]]) -> None:
        if not plugins:
            return

        with self._connect() as conn, conn.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO plugins (id, name, description, category, graph_type, plugin_type, embedding)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    name = EXCLUDED.name,
                    description = EXCLUDED.description,
                    category = EXCLUDED.category,
                    graph_type = EXCLUDED.graph_type,
                    plugin_type = EXCLUDED.plugin_type,
                    embedding = EXCLUDED.embedding
                """,
                [
                    (plugin.id, plugin.name, plugin.description, plugin.category,
                     plugin.graph_type, plugin.plugin_type, embedding)
                    for plugin, embedding in plugins
                ],
            )

    def search_tasks(self, embedding: np.ndarray, limit: int, offset: int) -> list[dict]:
        return self._search(
            """
            SELECT id, name, description, category
            FROM tasks
            ORDER BY embedding <=> %s
            LIMIT %s OFFSET %s
            """,
            embedding, limit, offset,
        )

    def search_plugins(self, embedding: np.ndarray, limit: int, offset: int) -> list[dict]:
        return self._search(
            """
            SELECT id, name, description, category
            FROM plugins
            ORDER BY embedding <=> %s
            LIMIT %s OFFSET %s
            """,
            embedding, limit, offset,
        )

    def _search(self, query: str, embedding: np.ndarray, limit: int, offset: int) -> list[dict]:
        with self._connect() as conn:
            conn.execute("SET LOCAL hnsw.iterative_scan = strict_order")
            return conn.execute(query, (embedding, limit, offset)).fetchall()
