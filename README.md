# Diabetes Risk API - Package, Deploy and Observe

ESOF401 Software Deployment and Maintenance - Final Assignment
**Student:** *Bora Kurtca 20252022131*

A small machine-learning service: a scikit-learn model that predicts diabetes risk
(Pima Indians Diabetes data set) is served through a FastAPI web API, packaged with
Docker, built and tested by GitHub Actions, and observed with Prometheus + Grafana
(metrics) and Grafana Loki (logs).

> Educational demo only - this is \*\*not\*\* a medical diagnosis tool.

!\[Architecture](docs/architecture.png)

## Chosen tools

|Phase|Tool|Files|
|-|-|-|
|Packaging|Docker Engine + Compose|`Dockerfile`, `docker-compose.yml`|
|Deployment (CI/CD)|GitHub Actions (+ GHCR)|`.github/workflows/ci.yml`|
|Monitoring|Prometheus + Grafana|`prometheus/\*.yml`, `grafana/\*\*`|
|Logging (bonus, 4th tool)|Grafana Loki (+ Alloy collector)|`alloy/config.alloy`, Loki data source|

## API

|Method|Path|Description|
|-|-|-|
|GET|`/health`|Service and model status (200 ok / 503 degraded)|
|GET|`/model-info`|Model name, version, test accuracy and ROC-AUC|
|POST|`/predict`|Diabetes risk for one patient|
|GET|`/metrics`|Prometheus metrics|
|GET|`/docs`|Interactive Swagger UI|

Example:

```bash
curl -X POST http://localhost:8000/predict -H "Content-Type: application/json" \\
  -d '{"pregnancies":2,"glucose":138,"blood\_pressure":72,"skin\_thickness":35,"insulin":0,"bmi":33.6,"diabetes\_pedigree":0.627,"age":47}'
# {"prediction":1,"label":"high\_risk","probability":0.6...,"model\_version":"1.0.0"}
```

## Run everything

Requirements: Docker Desktop (or Docker Engine + Compose), Python 3.10+ for the traffic script, 8 GB RAM.

```bash
git clone https://github.com/<your-user>/<repo>.git
cd <repo>

cp .env.example .env                                   # then edit your name / ID
python scripts/set\_student.py "Name Surname" 20XXXXXXX  # name in Grafana dashboard title

docker compose up -d --build
docker compose ps                                       # all containers "running", app "healthy"

python scripts/traffic.py --count 300                   # normal requests + errors + slow requests
```

|URL|What|
|-|-|
|http://localhost:8000/docs|API (Swagger)|
|http://localhost:9090|Prometheus (Status → Targets, Alerts)|
|http://localhost:3000|Grafana (user/password from `.env`, default admin/admin) → Dashboards → ESOF401|

Log search in Grafana → Explore → Loki:

```logql
{service="app"} | json                          # all logs
{service="app", level="ERROR"}                  # filter by level
{service="app"} | json | path="/predict" | status >= 400
{service="app"} |= "prediction made" | json | result="high\_risk"
```

Stop: `docker compose down` (add `-v` to delete stored metrics and dashboards).

## Run without Docker (development)

```bash
python -m venv .venv \&\& source .venv/bin/activate      # Windows: .venv\\Scripts\\activate
pip install -r requirements-dev.txt
python train.py                                        # creates model/model.joblib
pytest -v
uvicorn app.main:app --reload
```

## CI/CD pipeline

`.github/workflows/ci.yml` runs on every push to `main`:

1. **build** - install dependencies, train the model, upload it as an artifact
2. **test** - run pytest: API tests and a **model quality gate** (accuracy ≥ 0.65, ROC-AUC ≥ 0.75)
3. **package** - build the Docker image, smoke-test the container (`/health`, `/predict`),
push it to GitHub Container Registry as `ghcr.io/<user>/<repo>:<sha>` and `:latest`

No secrets are stored in the repository: GHCR uses the automatic `GITHUB\_TOKEN`,
Grafana credentials come from `.env` (ignored by git).

## Observability

**Metrics** (`/metrics`): `http\_requests\_total`, `http\_request\_duration\_seconds`
(from prometheus-fastapi-instrumentator) plus ML metrics:
`diabetes\_predictions\_total{result}`, `diabetes\_risk\_probability`,
`diabetes\_inference\_seconds`, `diabetes\_prediction\_errors\_total{reason}`, `diabetes\_model\_loaded`.

**Alerts** (`prometheus/alert\_rules.yml`): ApiDown, HighErrorRate (>5% 5xx),
SlowResponses (p95 > 1 s), ModelNotLoaded.

**Logs**: JSON lines on stdout with `level`, `message`, `path`, `status`, `duration\_ms`,
`request\_id`, `student\_id`. Alloy ships them to Loki and turns `level` into a label.

## Project structure

```
app/            FastAPI application (main.py, logging\_config.py)
data/           Pima Indians Diabetes data set (768 rows)
model/          trained model is written here (not committed)
tests/          pytest tests
train.py        model training script
prometheus/     scrape config + alert rules
grafana/        provisioned data sources + dashboard JSON
alloy/          log collector config (Docker → Loki)
scripts/        traffic generator, dashboard helpers
docs/           architecture diagram
```

## Data set

Pima Indians Diabetes Database - National Institute of Diabetes and Digestive and Kidney Diseases,
distributed via the UCI Machine Learning Repository / Kaggle.

