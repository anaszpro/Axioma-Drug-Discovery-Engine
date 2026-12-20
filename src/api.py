import os
import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from .evidence import UnknownTrialError, compare_evidence, has_evidence

DATABASE = Path(__file__).resolve().parents[1] / "data" / "evidence.sqlite3"
APP_VERSION = "v0.1.1"

app = FastAPI(title="Axioma", version=APP_VERSION)


@app.get("/health/live")
def liveness() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health/ready")
def readiness() -> dict[str, str]:
    try:
        ready = has_evidence(DATABASE)
    except sqlite3.Error as error:
        raise HTTPException(status_code=503, detail="Evidence database is unavailable.") from error

    if not ready:
        raise HTTPException(status_code=503, detail="Evidence database has no linked findings.")
    return {"status": "ready"}


@app.get("/api/version")
def version() -> dict[str, str]:
    return {"version": APP_VERSION, "commit_sha": os.getenv("AXIOMA_BUILD_SHA", "dev")}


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

FRONTEND_DIST = Path(__file__).resolve().parent / "frontend" / "dist"

if FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")