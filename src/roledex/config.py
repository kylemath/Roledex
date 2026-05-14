from pathlib import Path

DEFAULT_DATA_DIR = Path.cwd() / "data"
DEFAULT_DB_NAME = "roledex.sqlite3"


def data_dir() -> Path:
    p = DEFAULT_DATA_DIR
    p.mkdir(parents=True, exist_ok=True)
    return p


def db_path() -> Path:
    return data_dir() / DEFAULT_DB_NAME


def person_dir(slug: str) -> Path:
    p = data_dir() / "people" / slug
    p.mkdir(parents=True, exist_ok=True)
    return p
