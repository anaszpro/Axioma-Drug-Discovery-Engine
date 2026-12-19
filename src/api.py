from pathlib import Path

from fastapi import FastAPI, HTTPException

from .evidence import UnknownTrialError, compare_evidence

DATABASE = Path(__file__).resolve().parents[1] / "data" / "evidence.sqlite3"

app = FastAPI(title="Axioma")


@app.get("/api/evidence")
def get_evidence(
    medicine: str,
    outcome_id: str,
    excluded_trial_id: str | None = None,
) -> dict:
    try:
        return compare_evidence(DATABASE, medicine, outcome_id, excluded_trial_id)
    except UnknownTrialError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error