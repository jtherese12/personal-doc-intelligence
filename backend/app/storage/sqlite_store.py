import json
import sqlite3
from datetime import datetime, timezone
from backend.app.core.config import SQLITE_PATH, DATA_DIR


def _connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_sqlite():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                document_id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_type TEXT NOT NULL,
                chunk_count INTEGER NOT NULL,
                point_ids TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()


def add_document(document_id, filename, file_path, file_type, point_ids):
    with _connect() as conn:
        conn.execute("""
            INSERT INTO documents
            (document_id, filename, file_path, file_type, chunk_count, point_ids, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (document_id, filename, str(file_path), file_type, len(point_ids),
              json.dumps(point_ids), datetime.now(timezone.utc).isoformat()))
        conn.commit()


def list_documents():
    with _connect() as conn:
        rows = conn.execute("""
            SELECT document_id, filename, file_type, chunk_count, created_at
            FROM documents ORDER BY created_at DESC
        """).fetchall()
        return [dict(row) for row in rows]


def get_document(document_id):
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM documents WHERE document_id = ?", (document_id,)
        ).fetchone()
        return dict(row) if row else None


def remove_document(document_id):
    with _connect() as conn:
        conn.execute("DELETE FROM documents WHERE document_id = ?", (document_id,))
        conn.commit()
