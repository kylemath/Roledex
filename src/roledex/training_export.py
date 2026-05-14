"""Export communications as JSONL for supervised fine-tuning or RAG corpora."""

from __future__ import annotations

import json
from pathlib import Path

from roledex.db import get_conn


def export_messages_jsonl(
    db: Path,
    out: Path,
    person_slug: str | None = None,
    system_prompt: str | None = None,
) -> int:
    """
    Each line: {"messages": [{"role":"system"|"user","content":...}]}
    One record per stored communication; pair with assistant responses in a later pipeline if needed.
    """
    system_prompt = system_prompt or (
        "You are helping recall prior correspondence. Answer from context only."
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with get_conn(db) as conn:
        if person_slug:
            rows = conn.execute(
                """
                SELECT c.body, c.subject, c.medium, c.occurred_at, p.display_name
                FROM communications c
                JOIN persons p ON p.id = c.person_id
                WHERE p.slug = ?
                ORDER BY c.occurred_at NULLS LAST, c.id
                """,
                (person_slug,),
            )
        else:
            rows = conn.execute(
                """
                SELECT c.body, c.subject, c.medium, c.occurred_at, p.display_name
                FROM communications c
                JOIN persons p ON p.id = c.person_id
                ORDER BY p.slug, c.occurred_at NULLS LAST, c.id
                """
            )
        with out.open("w", encoding="utf-8") as f:
            for r in rows:
                header = f"[{r['medium']}] with {r['display_name']}"
                if r["subject"]:
                    header += f" — {r['subject']}"
                if r["occurred_at"]:
                    header += f" @ {r['occurred_at']}"
                user_content = f"{header}\n\n{r['body']}"
                rec = {
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content},
                    ]
                }
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                count += 1
    return count
