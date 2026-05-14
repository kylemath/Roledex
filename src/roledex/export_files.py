import json
from pathlib import Path

from roledex.config import person_dir
from roledex.repo import iter_communications_for_person


def export_person_json(db: Path, person_slug: str) -> Path:
    """Write `data/people/<slug>/archive.json` mirroring DB rows for that person."""
    out_dir = person_dir(person_slug)
    out_path = out_dir / "archive.json"
    items = []
    for row in iter_communications_for_person(db, person_slug):
        extra = row["extra_json"]
        items.append(
            {
                "id": row["id"],
                "medium": row["medium"],
                "subject": row["subject"],
                "body": row["body"],
                "source_label": row["source_label"],
                "occurred_at": row["occurred_at"],
                "created_at": row["created_at"],
                "extra": json.loads(extra) if extra else None,
            }
        )
    meta_path = out_dir / "meta.json"
    meta_path.write_text(
        json.dumps({"person_slug": person_slug, "count": len(items)}, indent=2),
        encoding="utf-8",
    )
    out_path.write_text(json.dumps(items, indent=2), encoding="utf-8")
    return out_path
