# diabetes-risk-api

![CI](https://github.com/borakurtca/esof401-diabetes-api/actions/workflows/ci.yml/badge.svg)

A small FastAPI service that serves a scikit-learn model for diabetes risk prediction,
packaged with Docker, built and tested with GitHub Actions, and monitored with
Prometheus, Grafana and Loki.

Built for the ESOF401 Software Deployment and Maintenance final assignment.
Bora Kurtca - 20252022131

> Not a medical tool. The model is trained on a public data set for demonstration only.

![Architecture](docs/architecture.png)

## Stack

| Stage | Tool | Config |
|---|---|---|
| Packaging | Docker, Docker Compose | `Dockerfile`, `docker-compose.yml` |
| CI/CD | GitHub Actions, GHCR | `.github/workflows/ci.yml` |
| Metrics | Prometheus, Grafana | `prometheus/`, `grafana/` |
| Logs | Loki, Grafana Alloy | `alloy/config.alloy` |

## Quick start

Requirements: Docker Desktop (or Docker Engine with the Compose plugin) and about 8 GB of RAM.
Python 3.10+ is only needed for the traffic script.

```bash
git clone https://github.com/borakurtca/esof401-diabetes-api.git
cd esof401-diabetes-api

cp .env.example .env
docker compose up -d --build
docker compose ps
```

The model is trained during the Docker build, so there is no separate training step.

| Service | URL |
|---|---|
| API docs (Swagger) | http://localhost:8000/docs |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (credentials in `.env`) |

The dashboard is provisioned automatically under Dashboards -> ESOF401.

To generate some load, including errors and slow requests:

```bash
python scripts/traffic.py --count 300
```

To stop everything:

```bash
docker compose down        # keep data
docker compose down -v     # also remove Prometheus and Grafana volumes
```

### Windows notes

- On PowerShell use `Copy-Item .env.example .env` instead of `cp`.
- Docker Desktop should run on the WSL 2 backend. If the engine does not start, enable the
  Virtual Machine Platform feature (`wsl --install` from an admin terminal) and reboot.
- Open a new terminal after installing Docker Desktop, otherwise `docker` may not be on `PATH`.

## API

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Service and model status |
| GET | `/model-info` | Model version and test metrics |
| POST | `/predict` | Risk prediction for one patient |
| GET | `/metrics` | Prometheus metrics |

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"pregnancies":2,"glucose":138,"blood_pressure":72,"skin_thickness":35,"insulin":0,"bmi":33.6,"diabetes_pedigree":0.627,"age":47}'
```

```json
{"prediction": 1, "label": "high_risk", "probability": 0.61, "model_version": "1.0.0"}
```

## CI/CD

The workflow runs on every push and pull request to `main`:

1. **build**: install dependencies, train the model, upload it as an artifact
2. **test**: run pytest, including a quality gate (accuracy >= 0.65, ROC-AUC >= 0.75)
3. **package**: build the image, smoke-test the container and push it to
   `ghcr.io/borakurtca/esof401-diabetes-api`

No credentials are committed. The registry push uses the built-in `GITHUB_TOKEN`,
and Grafana credentials are read from `.env`, which is git-ignored.

## Observability

**Metrics.** Standard HTTP metrics (`http_requests_total`, `http_request_duration_seconds`)
plus model metrics: `diabetes_predictions_total`, `diabetes_risk_probability`,
`diabetes_inference_seconds`, `diabetes_prediction_errors_total`, `diabetes_model_loaded`.

**Alerts** (`prometheus/alert_rules.yml`): `ApiDown`, `HighErrorRate` (5xx > 5%),
`SlowResponses` (p95 > 1s), `ModelNotLoaded`.

**Logs.** The app writes JSON logs to stdout. Alloy collects them from Docker and
sends them to Loki, with `level` as a label. Example queries in Grafana -> Explore -> Loki:

```logql
{service="app"} | json
{service="app", level="ERROR"}
{service="app"} | json | path="/predict" | status >= 400
```

## Local development

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python train.py
pytest -v
uvicorn app.main:app --reload
```

## Project layout

```
app/          FastAPI app and logging setup
alloy/        log collector config
data/         training data
docs/         architecture diagram
grafana/      provisioned data sources and dashboard
model/        trained model output (not committed)
prometheus/   scrape config and alert rules
scripts/      traffic generator and helpers
tests/        pytest suite
train.py      training script
```

## Data

Pima Indians Diabetes Database (National Institute of Diabetes and Digestive and Kidney Diseases),
available from the UCI Machine Learning Repository and Kaggle.
