from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from roledex.config import data_dir, db_path, person_dir
from roledex.db import init_db
from roledex.export_files import export_person_json
from roledex.repo import (
    add_communication,
    add_person,
    list_persons,
    search_fts,
)

app = typer.Typer(help="Roledex — archive communications per person, search, export for training.")
console = Console()


def _db_path(db: Optional[Path]) -> Path:
    return db if db is not None else db_path()


@app.command()
def init(db: Optional[Path] = typer.Option(None, "--db", help="SQLite path (default: ./data/roledex.sqlite3)")):
    """Create data directory and database."""
    data_dir()
    p = _db_path(db)
    init_db(p)
    console.print(f"Initialized database at [bold]{p}[/bold]")


@app.command("person-add")
def person_add(
    name: str = typer.Argument(..., help="Display name for this person"),
    notes: Optional[str] = typer.Option(None, "--notes", "-n"),
    db: Optional[Path] = typer.Option(None, "--db"),
):
    """Register a person (creates slug folder under data/people/)."""
    p = _db_path(db)
    if not p.exists():
        init_db(p)
    person = add_person(p, name, notes)
    person_dir(person.slug)
    console.print(
        f"Person [bold]{person.display_name}[/bold] → slug [cyan]{person.slug}[/cyan]"
    )


@app.command("ingest")
def ingest(
    person: str = typer.Option(..., "--person", "-p", help="Person slug (from person-add)"),
    medium: str = typer.Option(..., "--medium", "-m", help="e.g. email, sms, slack, call-notes"),
    file: Optional[Path] = typer.Option(
        None, "--file", "-f", help="Read body from file; omit to read stdin"
    ),
    subject: Optional[str] = typer.Option(None, "--subject", "-s"),
    source: Optional[str] = typer.Option(None, "--source", help="Origin label e.g. pasted, mbox-export"),
    occurred: Optional[str] = typer.Option(None, "--occurred", help="ISO time or date for the event"),
    db: Optional[Path] = typer.Option(None, "--db"),
):
    """Add one communication (paste via stdin or --file)."""
    p = _db_path(db)
    if not p.exists():
        console.print("Database missing; run [bold]roledex init[/bold] first.", style="red")
        raise typer.Exit(1)
    if file:
        body = file.read_text(encoding="utf-8")
    else:
        console.print("Paste message body, then Ctrl-D (EOF):", style="dim")
        body = sys.stdin.read()
    if not body.strip():
        console.print("Empty body.", style="red")
        raise typer.Exit(1)
    cid = add_communication(
        p,
        person_slug=person,
        medium=medium,
        body=body,
        subject=subject,
        source_label=source,
        occurred_at=occurred,
    )
    export_person_json(p, person)
    console.print(f"Saved communication [bold]#{cid}[/bold] and refreshed [cyan]data/people/{person}/[/cyan]")


@app.command("list")
def list_people(db: Optional[Path] = typer.Option(None, "--db")):
    """List registered people."""
    p = _db_path(db)
    if not p.exists():
        console.print("No database yet.", style="yellow")
        return
    people = list_persons(p)
    if not people:
        console.print("No people yet. Use [bold]roledex person-add[/bold].")
        return
    t = Table("slug", "name", "notes")
    for x in people:
        t.add_row(x.slug, x.display_name, (x.notes or "")[:60])
    console.print(t)


@app.command()
def search(
    query: str = typer.Argument(..., help="FTS5 query (words, AND/OR, phrases in quotes)"),
    limit: int = typer.Option(30, "--limit", "-n"),
    db: Optional[Path] = typer.Option(None, "--db"),
):
    """Full-text search across all stored communications."""
    p = _db_path(db)
    if not p.exists():
        console.print("No database yet.", style="yellow")
        return
    rows = search_fts(p, query, limit=limit)
    if not rows:
        console.print("No matches.")
        return
    for r in rows:
        console.print(f"[bold]{r['display_name']}[/bold] ({r['person_slug']}) · {r['medium']}")
        if r["subject"]:
            console.print(f"  [dim]{r['subject']}[/dim]")
        snippet = (r["body"] or "")[:400].replace("\n", " ")
        console.print(f"  {snippet}…" if len(r["body"] or "") > 400 else f"  {snippet}")
        console.print()


@app.command("export-person")
def export_person_cmd(
    slug: str = typer.Argument(..., help="Person slug"),
    db: Optional[Path] = typer.Option(None, "--db"),
):
    """Write data/people/<slug>/archive.json from the database."""
    p = _db_path(db)
    if not p.exists():
        raise typer.Exit(1)
    path = export_person_json(p, slug)
    console.print(f"Wrote [bold]{path}[/bold]")


@app.command("export-training")
def export_training_cmd(
    out: Path = typer.Option(Path("training/corpus.jsonl"), "--out", "-o"),
    person: Optional[str] = typer.Option(None, "--person", "-p"),
    db: Optional[Path] = typer.Option(None, "--db"),
):
    """JSONL for chat-style fine-tuning."""
    from roledex.training_export import export_messages_jsonl

    p = _db_path(db)
    n = export_messages_jsonl(p, out, person_slug=person)
    console.print(f"Wrote [bold]{n}[/bold] lines to {out}")


if __name__ == "__main__":
    app()
