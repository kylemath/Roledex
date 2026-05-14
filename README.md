![Roledex banner](assets/roledex-banner.png)

# Roledex

Local archive for **emails and other communications** tied to **individuals**: a SQLite database (medium, timestamps, full text) plus **per-person folders** under `data/people/<slug>/`. Use **full-text search** for themes and recall, and **JSONL export** as a starting point for fine-tuning or RAG.

## Setup

```bash
cd /path/to/Roledex
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Workflow

1. **Initialize** the DB and `data/` layout:

   ```bash
   roledex init
   ```

2. **Add a person** (creates a slug and `data/people/<slug>/`):

   ```bash
   roledex person-add "Alex Rivera" --notes "Work — design reviews"
   ```

3. **Ingest** pasted text or a file (stdin = paste until Ctrl-D):

   ```bash
   roledex ingest --person alex-rivera --medium email --subject "Q1 roadmap" --source pasted --file ./thread.txt
   # or
   roledex ingest -p alex-rivera -m sms --source iphone-export < message.txt
   ```

4. **Search** across everyone (SQLite FTS5 — keywords, `OR`, quoted phrases):

   ```bash
   roledex search "deadline OR slip"
   roledex search '"payment terms"'
   ```

5. **Per-person JSON mirror** of the DB (refreshed on each `ingest` for that person):

   - `data/people/<slug>/archive.json`
   - `data/people/<slug>/meta.json`

6. **Training export (A)** — chat-shaped JSONL you can adapt for LoRA / SFT / distillation:

   ```bash
   roledex export-training --out training/corpus.jsonl
   roledex export-training -p alex-rivera -o training/alex.jsonl
   ```

   Or without installing the CLI package path:

   ```bash
   python training/export_jsonl.py --db data/roledex.sqlite3 --out training/corpus.jsonl
   ```

## Querying and themes (B)

- **Structured query**: use any SQLite client on `data/roledex.sqlite3` — tables `persons`, `communications`.
- **Exploratory search**: `roledex search` for phrases and connections in wording across people and media.
- **Heavier semantic search** (optional): install `sentence-transformers`, embed `body` into a vector store or sqlite-vec, and query by similarity; the JSONL export is compatible with embedding pipelines.

## Privacy

This tool is for **your** data on **your** machine. Do not commit real archives; keep `data/` out of git (see `.gitignore`).

## Preview

<p align="center">
  <img src="screenshot.png" alt="Project screenshot" width="720" />
</p>

