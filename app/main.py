"""Diabetes risk prediction API (ESOF401 final assignment).

Endpoints
  GET  /            short description
  GET  /health      service + model status
  GET  /model-info  model name, version and test accuracy
  POST /predict     diabetes risk prediction for one patient
  GET  /metrics     Prometheus metrics (added by the instrumentator)
  GET  /simulate/error, /simulate/slow   used only to generate demo traffic

NOTE: educational demo, not a medical diagnosis tool.
"""
import asyncio
import os
import random
import time
import uuid
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from prometheus_client import Counter, Gauge, Histogram
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel, Field

from app.logging_config import STUDENT_ID, STUDENT_NAME, setup_logging

logger = setup_logging()

MODEL_PATH = Path(os.getenv("MODEL_PATH", Path(__file__).resolve().parent.parent / "model" / "model.joblib"))

# ---------------------------------------------------------------- metrics ---
PREDICTIONS = Counter(
    "diabetes_predictions_total", "Number of predictions by predicted class", ["result"]
)
PREDICTION_ERRORS = Counter(
    "diabetes_prediction_errors_total", "Number of failed or rejected prediction requests", ["reason"]
)
INFERENCE_SECONDS = Histogram(
    "diabetes_inference_seconds", "Time spent inside model.predict_proba",
    buckets=(0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25),
)
RISK_PROBABILITY = Histogram(
    "diabetes_risk_probability", "Distribution of predicted diabetes probability",
    buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
)
MODEL_LOADED = Gauge("diabetes_model_loaded", "1 if the model is loaded, otherwise 0")

# ------------------------------------------------------------------ model ---
MODEL: dict = {"pipeline": None, "metadata": {}}


def load_model() -> None:
    try:
        bundle = joblib.load(MODEL_PATH)
        MODEL["pipeline"] = bundle["pipeline"]
        MODEL["metadata"] = bundle["metadata"]
        MODEL_LOADED.set(1)
        logger.info("model loaded", extra={"model_path": str(MODEL_PATH), **MODEL["metadata"]})
    except Exception as exc:  # noqa: BLE001 - we want to log any load failure
        MODEL_LOADED.set(0)
        logger.error("model could not be loaded", extra={"model_path": str(MODEL_PATH), "error": str(exc)})


app = FastAPI(
    title="Diabetes Risk API",
    description=f"ESOF401 final assignment - {STUDENT_NAME} ({STUDENT_ID})",
    version="1.0.0",
)

# Exposes /metrics with http_requests_total, http_request_duration_seconds ...
Instrumentator(excluded_handlers=["/metrics"]).instrument(app).expose(app, include_in_schema=False)


@app.on_event("startup")
def startup() -> None:
    load_model()
    logger.info("service started", extra={"event": "startup"})


# ---------------------------------------------------------- request log ----
@app.middleware("http")
async def access_log(request: Request, call_next):
    request_id = request.headers.get("x-request-id", uuid.uuid4().hex[:12])
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        duration = round((time.perf_counter() - start) * 1000, 2)
        logger.exception("unhandled error", extra={
            "request_id": request_id, "method": request.method,
            "path": request.url.path, "status": 500, "duration_ms": duration,
        })
        return JSONResponse(status_code=500, content={"detail": "internal server error", "request_id": request_id})

    duration = round((time.perf_counter() - start) * 1000, 2)
    if request.url.path != "/metrics":  # Prometheus scrapes every few seconds; skip the noise
        if response.status_code >= 500:
            log = logger.error
        elif response.status_code >= 400:
            log = logger.warning
        else:
            log = logger.info
        log("request completed", extra={
            "request_id": request_id, "method": request.method,
            "path": request.url.path, "status": response.status_code, "duration_ms": duration,
        })
    response.headers["x-request-id"] = request_id
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    PREDICTION_ERRORS.labels(reason="invalid_input").inc()
    logger.warning("invalid input rejected", extra={"path": request.url.path, "errors": exc.errors()})
    return JSONResponse(status_code=422, content={"detail": exc.errors()})


# ---------------------------------------------------------------- schemas ---
class PatientData(BaseModel):
    pregnancies: int = Field(..., ge=0, le=20, examples=[2])
    glucose: float = Field(..., gt=0, le=300, description="Plasma glucose (mg/dL)", examples=[138])
    blood_pressure: float = Field(..., gt=0, le=200, description="Diastolic (mm Hg)", examples=[72])
    skin_thickness: float = Field(..., ge=0, le=100, description="Triceps skinfold (mm), 0 = unknown", examples=[35])
    insulin: float = Field(..., ge=0, le=900, description="2-hour serum insulin, 0 = unknown", examples=[0])
    bmi: float = Field(..., gt=0, le=80, examples=[33.6])
    diabetes_pedigree: float = Field(..., ge=0, le=3, examples=[0.627])
    age: int = Field(..., ge=1, le=120, examples=[47])


class Prediction(BaseModel):
    prediction: int
    label: str
    probability: float
    model_version: str


# -------------------------------------------------------------- endpoints ---
@app.get("/")
def root():
    return {
        "service": "diabetes-risk-api",
        "student": f"{STUDENT_NAME} ({STUDENT_ID})",
        "docs": "/docs",
        "disclaimer": "Educational demo only - not a medical diagnosis.",
    }


@app.get("/health")
def health():
    loaded = MODEL["pipeline"] is not None
    body = {
        "status": "ok" if loaded else "degraded",
        "model_loaded": loaded,
        "model_version": MODEL["metadata"].get("model_version"),
    }
    return JSONResponse(status_code=200 if loaded else 503, content=body)


@app.get("/model-info")
def model_info():
    if MODEL["pipeline"] is None:
        raise HTTPException(status_code=503, detail="model not loaded")
    return MODEL["metadata"]


@app.post("/predict", response_model=Prediction)
def predict(patient: PatientData):
    if MODEL["pipeline"] is None:
        PREDICTION_ERRORS.labels(reason="model_not_loaded").inc()
        logger.error("prediction requested but model is not loaded")
        raise HTTPException(status_code=503, detail="model not loaded")

    data = patient.model_dump()
    row = pd.DataFrame([data])
    # Same rule as in training: 0 means "not measured" for these two columns.
    for col in ("skin_thickness", "insulin"):
        if row.at[0, col] == 0:
            row.at[0, col] = float("nan")

    with INFERENCE_SECONDS.time():
        proba = float(MODEL["pipeline"].predict_proba(row)[0, 1])

    pred = int(proba >= 0.5)
    label = "high_risk" if pred else "low_risk"
    PREDICTIONS.labels(result=label).inc()
    RISK_PROBABILITY.observe(proba)

    if data["glucose"] >= 200:
        logger.warning("very high glucose value received", extra={"glucose": data["glucose"]})

    logger.info("prediction made", extra={
        "result": label, "probability": round(proba, 4),
        "glucose": data["glucose"], "bmi": data["bmi"], "age": data["age"],
    })
    return Prediction(
        prediction=pred, label=label, probability=round(proba, 4),
        model_version=MODEL["metadata"].get("model_version", "unknown"),
    )


# ------------------------------------------- demo helpers (traffic gen) ----
@app.get("/simulate/error", include_in_schema=False)
def simulate_error():
    PREDICTION_ERRORS.labels(reason="simulated").inc()
    logger.error("simulated internal error", extra={"event": "simulate_error"})
    raise HTTPException(status_code=500, detail="simulated error")


@app.get("/simulate/slow", include_in_schema=False)
async def simulate_slow():
    delay = round(random.uniform(1.0, 2.5), 2)
    await asyncio.sleep(delay)
    logger.warning("slow request simulated", extra={"event": "simulate_slow", "delay_s": delay})
    return {"slept_seconds": delay}
