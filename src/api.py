import os
import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from .evidence import UnknownTrialError, compare_evidence, has_evidence
from .telemetry import REGISTRY, RequestMetrics, record_trial_exclusion

DATABASE = Path(__file__).resolve().parents[1] / "data" / "evidence.sqlite3"
APP_VERSION = "v0.1.1"

app = FastAPI(title="Axioma", version=APP_VERSION)
app.add_middleware(RequestMetrics)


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


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return Response(generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/evidence")
def get_evidence(
    medicine: str,
    outcome_id: str,
    excluded_trial_id: str | None = None,
) -> dict:
    try:
        comparison = compare_evidence(DATABASE, medicine, outcome_id, excluded_trial_id)
    except UnknownTrialError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    if excluded_trial_id is not None:
        record_trial_exclusion(excluded_trial_id, len(comparison["included"]), len(comparison["removed"]))
    return comparison

FRONTEND_DIST = Path(__file__).resolve().parent / "frontend" / "dist"

if FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
