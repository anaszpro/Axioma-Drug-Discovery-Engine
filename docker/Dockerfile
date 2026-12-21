# syntax=docker/dockerfile:1
FROM node:24-bookworm-slim AS frontend
WORKDIR /build/frontend
COPY src/frontend/package.json src/frontend/package-lock.json ./
RUN npm ci
COPY src/frontend/ ./
RUN npm run build

FROM python:3.13-slim-trixie AS evidence
WORKDIR /build
COPY src/import_evidence.py src/import_evidence.py
COPY data/curated/ data/curated/
RUN python src/import_evidence.py

FROM python:3.13-slim-trixie AS runtime
WORKDIR /app
ARG AXIOMA_BUILD_SHA=dev
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    AXIOMA_BUILD_SHA=${AXIOMA_BUILD_SHA}

COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY src/api.py src/evidence.py src/telemetry.py src/
COPY --from=frontend /build/frontend/dist/ src/frontend/dist/
COPY --from=evidence /build/data/evidence.sqlite3 data/evidence.sqlite3
RUN chmod 0755 /app/data && chmod 0444 /app/data/evidence.sqlite3

USER 10001:10001
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health/ready', timeout=2).close()"]

CMD ["python", "-m", "uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
