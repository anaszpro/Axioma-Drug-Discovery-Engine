# Axioma

Axioma helps researchers trace published results to their underlying clinical trials and see which findings remain when one trial is set aside. The current backend covers published lung-function findings for nintedanib versus placebo in INPULSIS-1 and INPULSIS-2.

## Run with Docker

Start Docker Desktop, then run this from the repository root:

```powershell
docker compose up --build --wait
```

Open [Axioma](http://127.0.0.1:18080/). To stop the app, run:

```powershell
docker compose down
```

## Run on local Kubernetes

With Docker Desktop running and Kind and `kubectl` installed, run these commands from the repository root to create a fresh cluster and deploy Axioma:

```powershell
kind create cluster --name axioma --config k8s/kind-config.yml --wait 5m
$axiomaBuildSha = git rev-parse HEAD
docker build --build-arg "AXIOMA_BUILD_SHA=$axiomaBuildSha" -t axioma:kind-dev -f docker/Dockerfile .
kind load docker-image axioma:kind-dev --name axioma
kubectl --context kind-axioma apply -f k8s/app.yaml
kubectl --context kind-axioma -n axioma rollout status deployment/axioma
```

Open [Axioma](http://127.0.0.1:18081/) or check the [running version](http://127.0.0.1:18081/api/version).

## Live delivery

After a reviewed merge to `main`, GitHub Actions checks the code, scans and publishes a commit-tagged image to GHCR, and updates the `deploy` branch. Flux watches that branch and rolls out the image to Kind. Actions verifies the deployed commit at the [public version endpoint](https://tuff15.tail236c98.ts.net/api/version).

## Run locally

Use Python 3.13. Run these commands in PowerShell from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\src\import_evidence.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

Open the [interactive API documentation](http://127.0.0.1:8000/docs).

## Evidence API

`GET /api/evidence` takes `medicine` and `outcome_id`. For the current dataset, use `Nintedanib` and `fvc_annual_rate`. To set aside INPULSIS-2, add `excluded_trial_id=NCT01335477`. The response lists included findings, removed findings with reasons, and the distinct trials still represented.

### Run the frontend

Use Set aside a trial to see which findings are removed and why. Click Undo exclusion to restore the baseline.

Use Node.js 24. Keep FastAPI running on port 8000. In a second PowerShell window, run these commands from the repository root.

```powershell
Set-Location .\src\frontend
npm.cmd ci
npm.cmd run dev
```

Open [Axioma](http://127.0.0.1:5173/). The baseline screen shows the three published lung-function findings and their source links. Run `npm.cmd run build` in the frontend folder to check TypeScript and build the site.

## Operational endpoints

- `GET /health/live` checks that the API responds.
- `GET /health/ready` checks that SQLite can serve linked evidence. It returns HTTP 503 when evidence is unavailable.
- `GET /api/version` returns the visible app version and the build commit ID. Local runs report `dev` unless `AXIOMA_BUILD_SHA` is supplied.
- `GET /metrics` exposes Prometheus request counts, latency, status codes, and the number of successful trial exclusions. Request metrics group by route and status code.

## Observability

With Axioma running on Kind, install the monitoring stack using Helm and `kubectl` from the repository root. The Helm chart supplies Prometheus, Alertmanager, Grafana, and Kubernetes metrics collectors. Alloy collects the Axioma pods' logs through the Kubernetes API and sends them to Loki. Prometheus and Loki retain up to three days locally.

```powershell
.\monitoring\install.ps1
kubectl --context kind-axioma -n monitoring get pods
```

Open a PowerShell window for the Grafana port-forward, which makes the cluster service available on your laptop.

```powershell
kubectl --context kind-axioma -n monitoring port-forward svc/axioma-monitoring-grafana 13000:80
```

Open [Grafana](http://127.0.0.1:13000/) and sign in as `admin`. Retrieve the generated password locally in a second PowerShell window.

```powershell
$grafanaSecret = kubectl --context kind-axioma -n monitoring get secret axioma-monitoring-grafana -o jsonpath='{.data.admin-password}'
[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($grafanaSecret))
```

Under **Dashboards**, open **Axioma observability**. The [dashboard JSON](monitoring/axioma-dashboard.json) is also the export for submission. In Axioma, set aside INPULSIS-2 and watch the **Trial exclusions** panel. Enter `trial_exclusion` in the dashboard's **Log contains** field to find the completed request, including the trial ID and the included and removed counts. Allow a scrape interval or two for the new sample to arrive.

The `AxiomaMetricsUnavailable` alert fires after one minute of a failed or missing app scrape target. To exercise it, use a disposable Kind cluster with this stack and the app installed. Scale the test Axioma Deployment to zero, wait for the alert to fire, then restore two replicas and confirm it clears in Prometheus. The alert is visible in Prometheus and Alertmanager. The default receiver is local to the stack. Alloy implements the pod-log collection proposed as the Promtail replacement for submission.

## Architecture

A Python importer validates the curated CSVs in `data/curated/` and builds SQLite. FastAPI reads SQLite and uses the comparison logic in `src/evidence.py`. The tests cover lookup and citations, trial exclusion and undo, invalid trial IDs, and an empty comparison.

## Contributions

[anaszpro](https://github.com/anaszpro) implemented and verified the current backend milestone with Codex assistance for source verification, code guidance, and test review.

[Kaleem205](https://github.com/Kaleem205) configured and verified the Kind deployment, GitHub Actions checks and image publishing, and Flux sync.

Codex implemented the application metrics, Prometheus and Alertmanager setup, Alloy and Loki log collection, and Grafana dashboard after Arbaz handed over the observability work.
