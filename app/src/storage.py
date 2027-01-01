"""Camada de armazenamento.

- Com DATABASE_URL definido → Postgres (ambiente local com compose).
- Sem DATABASE_URL → memória (AWS/Azure no lab, para não pagar banco gerenciado).
"""

import threading
from datetime import UTC, datetime


class MemoryStorage:
    kind = "memory"

    def __init__(self):
        self._notes = []
        self._lock = threading.Lock()

    def ping(self) -> bool:
        return True

    def list_notes(self):
        with self._lock:
            return list(self._notes)

    def add_note(self, text: str):
        with self._lock:
            note = {
                "id": len(self._notes) + 1,
                "text": text,
                "created_at": datetime.now(UTC).isoformat(),
            }
            self._notes.append(note)
            return note


class PostgresStorage:
    kind = "postgres"

    def __init__(self, dsn: str):
        import psycopg  # import tardio: só precisa do driver quando usa Postgres

        self._psycopg = psycopg
        self._dsn = dsn
        self._initialized = False

    def _connect(self):
        return self._psycopg.connect(self._dsn, connect_timeout=2)

    def _ensure_schema(self):
        if self._initialized:
            return
        with self._connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS notes ("
                " id SERIAL PRIMARY KEY,"
                " text TEXT NOT NULL,"
                " created_at TIMESTAMPTZ NOT NULL DEFAULT now())"
            )
        self._initialized = True

    def ping(self) -> bool:
        try:
            with self._connect() as conn:
                conn.execute("SELECT 1")
            self._ensure_schema()
            return True
        except Exception:
            return False

    def list_notes(self):
        self._ensure_schema()
        with self._connect() as conn:
            rows = conn.execute("SELECT id, text, created_at FROM notes ORDER BY id").fetchall()
        return [{"id": r[0], "text": r[1], "created_at": r[2].isoformat()} for r in rows]

    def add_note(self, text: str):
        self._ensure_schema()
        with self._connect() as conn:
            row = conn.execute(
                "INSERT INTO notes (text) VALUES (%s) RETURNING id, created_at", (text,)
            ).fetchone()
        return {"id": row[0], "text": text, "created_at": row[1].isoformat()}


def build_storage(database_url: str | None):
    if database_url:
        return PostgresStorage(database_url)
    return MemoryStorage()
