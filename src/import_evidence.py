import csv
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
TABLES = ("trials", "publications", "outcomes", "results", "result_trials")

SCHEMA = """
CREATE TABLE trials (
    trial_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    medicine TEXT NOT NULL,
    comparator TEXT NOT NULL,
    design TEXT NOT NULL,
    registry_url TEXT NOT NULL
) STRICT;

CREATE TABLE publications (
    publication_pmid TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    authors TEXT NOT NULL,
    year INTEGER NOT NULL,
    journal TEXT NOT NULL,
    doi TEXT NOT NULL,
    url TEXT NOT NULL
) STRICT;

CREATE TABLE outcomes (
    outcome_id TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    definition TEXT NOT NULL
) STRICT;

CREATE TABLE results (
    result_id TEXT PRIMARY KEY,
    publication_pmid TEXT NOT NULL REFERENCES publications(publication_pmid),
    outcome_id TEXT NOT NULL REFERENCES outcomes(outcome_id),
    comparator TEXT NOT NULL,
    follow_up_weeks INTEGER NOT NULL,
    effect_measure TEXT NOT NULL,
    unit TEXT,
    treatment_estimate REAL,
    comparator_estimate REAL,
    effect_estimate REAL NOT NULL,
    confidence_level_percent REAL,
    ci_lower REAL,
    ci_upper REAL,
    p_value TEXT,
    source_location TEXT NOT NULL
) STRICT;

CREATE TABLE result_trials (
    result_id TEXT NOT NULL REFERENCES results(result_id),
    trial_id TEXT NOT NULL REFERENCES trials(trial_id),
    PRIMARY KEY (result_id, trial_id)
) STRICT;
"""


def load_table(db: sqlite3.Connection, table: str) -> None:
    path = DATA_DIR / "curated" / f"{table}.csv"
    columns = [column[1] for column in db.execute(f"PRAGMA table_info({table})")]
    placeholders = ", ".join(f":{column}" for column in columns)
    insert = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"

    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        headers = reader.fieldnames or []
        if len(headers) != len(columns) or set(headers) != set(columns):
            raise ValueError(f"{path.name}: expected columns {', '.join(columns)}")

        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path.name}:{reader.line_num}: wrong number of fields")
            values = {key: value.strip() or None for key, value in row.items()}
            try:
                db.execute(insert, values)
            except sqlite3.IntegrityError as error:
                raise ValueError(f"{path.name}:{reader.line_num}: {error}") from error


def build_database(output: Path = DATA_DIR / "evidence.sqlite3") -> Path:
    with TemporaryDirectory(dir=output.parent) as folder:
        staged = Path(folder) / output.name
        with closing(sqlite3.connect(staged)) as db, db:
            db.execute("PRAGMA foreign_keys = ON")
            db.executescript(SCHEMA)
            for table in TABLES:
                load_table(db, table)

            unlinked = db.execute("""
                SELECT result_id FROM results
                WHERE result_id NOT IN (SELECT result_id FROM result_trials)
                LIMIT 1
            """).fetchone()
            if unlinked:
                raise ValueError(f"Result {unlinked[0]} has no linked trial")

        staged.replace(output)
    return output


if __name__ == "__main__":
    try:
        database = build_database()
    except (OSError, ValueError, sqlite3.Error) as error:
        raise SystemExit(f"Import failed: {error}") from error
    print(f"Built {database.relative_to(DATA_DIR.parent)}")