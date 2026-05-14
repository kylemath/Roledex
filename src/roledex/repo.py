from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from roledex.db import get_conn
from roledex.slugify import slugify


@dataclass
class Person:
    id: int
    slug: str
    display_name: str
    notes: str | None


def add_person(db: Path, display_name: str, notes: str | None = None) -> Person:
    slug = slugify(display_name)
    with get_conn(db) as conn:
        cur = conn.execute(
            """
            INSERT INTO persons (slug, display_name, notes)
            VALUES (?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                display_name = excluded.display_name,
                notes = COALESCE(excluded.notes, persons.notes)
            RETURNING id, slug, display_name, notes
            """,
            (slug, display_name, notes),
        )
        row = cur.fetchone()
    person_dir(slug)
    return Person(row["id"], row["slug"], row["display_name"], row["notes"])


def get_person_by_slug(db: Path, slug: str) -> Person | None:
    with get_conn(db) as conn:
        row = conn.execute(
            "SELECT id, slug, display_name, notes FROM persons WHERE slug = ?",
            (slug,),
        ).fetchone()
    if not row:
        return None
    return Person(row["id"], row["slug"], row["display_name"], row["notes"])


def list_persons(db: Path) -> list[Person]:
    with get_conn(db) as conn:
        rows = conn.execute(
            "SELECT id, slug, display_name, notes FROM persons ORDER BY display_name"
        ).fetchall()
    return [Person(r["id"], r["slug"], r["display_name"], r["notes"]) for r in rows]


def add_communication(
    db: Path,
    person_slug: str,
    medium: str,
    body: str,
    subject: str | None = None,
    source_label: str | None = None,
    occurred_at: str | None = None,
    extra: dict[str, Any] | None = None,
) -> int:
    p = get_person_by_slug(db, person_slug)
    if not p:
        raise ValueError(f"Unknown person slug: {person_slug}")
    extra_json = json.dumps(extra) if extra else None
    with get_conn(db) as conn:
        cur = conn.execute(
            """
            INSERT INTO communications
            (person_id, medium, subject, body, source_label, occurred_at, extra_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                p.id,
                medium,
                subject,
                body,
                source_label,
                occurred_at
                or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                extra_json,
            ),
        )
        comm_id = int(cur.lastrowid)
    return comm_id


def iter_communications_for_person(
    db: Path, person_slug: str
) -> Iterator[sqlite3.Row]:
    p = get_person_by_slug(db, person_slug)
    if not p:
        raise ValueError(f"Unknown person slug: {person_slug}")
    with get_conn(db) as conn:
        yield from conn.execute(
            """
            SELECT c.*, p.slug AS person_slug, p.display_name
            FROM communications c
            JOIN persons p ON p.id = c.person_id
            WHERE c.person_id = ?
            ORDER BY c.occurred_at NULLS LAST, c.id
            """,
            (p.id,),
        )


def search_fts(db: Path, query: str, limit: int = 50) -> list[sqlite3.Row]:
    """BM25-style ranking via fts5."""
    with get_conn(db) as conn:
        rows = conn.execute(
            """
            SELECT
                c.id,
                c.medium,
                c.subject,
                c.body,
                c.occurred_at,
                p.slug AS person_slug,
                p.display_name,
                bm25(comms_fts) AS rank
            FROM comms_fts
            JOIN communications c ON c.id = comms_fts.rowid
            JOIN persons p ON p.id = c.person_id
            WHERE comms_fts MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (query, limit),
        ).fetchall()
    return rows
