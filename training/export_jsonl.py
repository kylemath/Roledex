"""Export Roledex DB to JSONL (run from repo root: python training/export_jsonl.py)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

from roledex.config import db_path
from roledex.training_export import export_messages_jsonl


def main() -> None:
    ap = argparse.ArgumentParser(description="Export Roledex DB to JSONL for training")
    ap.add_argument("--db", type=Path, default=db_path())
    ap.add_argument("--out", type=Path, default=Path("training/corpus.jsonl"))
    ap.add_argument("--person", help="Limit to one person slug")
    ap.add_argument("--system", help="Override default system prompt string")
    args = ap.parse_args()
    n = export_messages_jsonl(args.db, args.out, args.person, args.system)
    print(f"Wrote {n} records to {args.out}")


if __name__ == "__main__":
    main()
