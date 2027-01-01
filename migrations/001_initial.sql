CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS tasks (
    id UUID PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    category TEXT,
    embedding vector(1024) NOT NULL
);

CREATE TABLE IF NOT EXISTS plugins (
    id UUID PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    category TEXT,
    graph_type TEXT,
    plugin_type TEXT,
    embedding vector(1024) NOT NULL
);

CREATE INDEX IF NOT EXISTS tasks_embedding_hnsw_idx
    ON tasks USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS plugins_embedding_hnsw_idx
    ON plugins USING hnsw (embedding vector_cosine_ops);
