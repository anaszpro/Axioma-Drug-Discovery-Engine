import json
import sqlite3
from contextlib import closing
from pathlib import Path



class UnknownTrialError(ValueError):
    """The trial ID is unknown for the selected medicine."""

def _open_evidence(database: Path) -> sqlite3.Connection:
    uri = f"{database.resolve().as_uri()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def has_evidence(database: Path) -> bool:
    with closing(_open_evidence(database)) as db:
        result = db.execute("""
            SELECT 1
            FROM results AS r
            JOIN outcomes AS o ON o.outcome_id = r.outcome_id
            JOIN publications AS p ON p.publication_pmid = r.publication_pmid
            JOIN result_trials AS l ON l.result_id = r.result_id
            JOIN trials AS t ON t.trial_id = l.trial_id
            LIMIT 1
        """).fetchone()
    return result is not None


def compare_evidence(
    
    database: Path,
    medicine: str,
    outcome_id: str,
    excluded_trial_id: str | None = None,
) -> dict:
    with closing(_open_evidence(database)) as db:
        db.row_factory = sqlite3.Row
        if excluded_trial_id is not None:
            trial = db.execute(
                "SELECT name FROM trials WHERE trial_id = ? AND medicine = ?",
                (excluded_trial_id, medicine),
            ).fetchone()
            if trial is None:
                raise UnknownTrialError(f"Unknown trial for {medicine}: {excluded_trial_id}")

        rows = db.execute(
            """
            SELECT r.*, p.title AS publication_title, p.url AS publication_url,
                   (SELECT json_group_array(trial_id) FROM result_trials
                    WHERE result_id = r.result_id) AS linked_trials
            FROM results AS r
            JOIN publications AS p ON p.publication_pmid = r.publication_pmid
            WHERE r.outcome_id = ?
              AND EXISTS (
                  SELECT 1 FROM result_trials AS l
                  JOIN trials AS t ON t.trial_id = l.trial_id
                  WHERE l.result_id = r.result_id AND t.medicine = ?
              )
            ORDER BY r.result_id
            """,
            (outcome_id, medicine),
        ).fetchall()

    included = []
    removed = []
    for row in rows:
        result = dict(row)
        result["trial_ids"] = sorted(json.loads(result.pop("linked_trials")))
        if excluded_trial_id in result["trial_ids"]:
            result["removal_reason"] = f"Uses data from {excluded_trial_id}"
            removed.append(result)
        else:
            included.append(result)

    return {
        "excluded_trial_id": excluded_trial_id,
        "included": included,
        "removed": removed,
        "included_trial_ids": sorted({
            trial_id for result in included for trial_id in result["trial_ids"]
        }),
    }