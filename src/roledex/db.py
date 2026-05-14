import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS persons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS communications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id INTEGER NOT NULL REFERENCES persons(id) ON DELETE CASCADE,
    medium TEXT NOT NULL,
    subject TEXT,
    body TEXT NOT NULL,
    source_label TEXT,
    occurred_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    extra_json TEXT
);

CREATE VIRTUAL TABLE IF NOT EXISTS comms_fts USING fts5(
    body,
    subject,
    medium,
    content='communications',
    content_rowid='id',
    tokenize = 'porter'
);

CREATE TRIGGER IF NOT EXISTS comms_ai AFTER INSERT ON communications BEGIN
    INSERT INTO comms_fts(rowid, body, subject, medium)
    VALUES (new.id, new.body, coalesce(new.subject,''), new.medium);
END;

CREATE TRIGGER IF NOT EXISTS comms_ad AFTER DELETE ON communications BEGIN
    INSERT INTO comms_fts(comms_fts, rowid, body, subject, medium)
    VALUES ('delete', old.id, old.body, coalesce(old.subject,''), old.medium);
END;

CREATE TRIGGER IF NOT EXISTS comms_au AFTER UPDATE ON communications BEGIN
    INSERT INTO comms_fts(comms_fts, rowid, body, subject, medium)
    VALUES ('delete', old.id, old.body, coalesce(old.subject,''), old.medium);
    INSERT INTO comms_fts(rowid, body, subject, medium)
    VALUES (new.id, new.body, coalesce(new.subject,''), new.medium);
END;

CREATE INDEX IF NOT EXISTS idx_comms_person ON communications(person_id);
CREATE INDEX IF NOT EXISTS idx_comms_medium ON communications(medium);
CREATE INDEX IF NOT EXISTS idx_comms_occurred ON communications(occurred_at);
"""


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path: Path) -> None:
    with connect(path) as conn:
        conn.executescript(SCHEMA)
        conn.commit()


@contextmanager
def get_conn(path: Path):
    conn = connect(path)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
