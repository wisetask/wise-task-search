from pathlib import Path

import psycopg


MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def apply_migrations(database_url: str) -> None:
    with psycopg.connect(database_url) as conn:
        # Serialize startup migrations when several workers share a database.
        conn.execute("SELECT pg_advisory_xact_lock(728381120231134711)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS search_schema_migrations (
                version TEXT PRIMARY KEY
            )
            """)
        applied = {
            version for (version,) in
            conn.execute("SELECT version FROM search_schema_migrations")
        }
        for migration in sorted(MIGRATIONS_DIR.glob("*.sql")):
            if migration.name in applied:
                continue
            conn.execute(migration.read_text(encoding="utf-8"))
            conn.execute(
                "INSERT INTO search_schema_migrations (version) VALUES (%s)",
                (migration.name,),
            )
