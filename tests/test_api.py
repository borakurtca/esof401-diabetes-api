"""Automated tests run by the CI pipeline (pytest)."""
import joblib
import pytest
from fastapi.testclient import TestClient

from app.main import MODEL_PATH, app

VALID_PATIENT = {
    "pregnancies": 2, "glucose": 138, "blood_pressure": 72, "skin_thickness": 35,
    "insulin": 0, "bmi": 33.6, "diabetes_pedigree": 0.627, "age": 47,
}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # "with" runs the startup event -> model is loaded
        yield c


def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["model_loaded"] is True


def test_predict_valid_input(client):
    r = client.post("/predict", json=VALID_PATIENT)
    assert r.status_code == 200
    body = r.json()
    assert body["prediction"] in (0, 1)
    assert body["label"] in ("low_risk", "high_risk")
    assert 0.0 <= body["probability"] <= 1.0


def test_predict_high_glucose_is_higher_risk(client):
    low = client.post("/predict", json={**VALID_PATIENT, "glucose": 85, "bmi": 22}).json()
    high = client.post("/predict", json={**VALID_PATIENT, "glucose": 197, "bmi": 40}).json()
    assert high["probability"] > low["probability"]


def test_predict_invalid_input_rejected(client):
    r = client.post("/predict", json={**VALID_PATIENT, "glucose": -5})
    assert r.status_code == 422


def test_predict_missing_field_rejected(client):
    bad = dict(VALID_PATIENT)
    bad.pop("age")
    assert client.post("/predict", json=bad).status_code == 422


def test_model_info(client):
    r = client.get("/model-info")
    assert r.status_code == 200
    assert r.json()["model_version"]


def test_metrics_endpoint(client):
    client.post("/predict", json=VALID_PATIENT)
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "diabetes_predictions_total" in r.text
    assert "http_requests_total" in r.text


def test_model_quality_gate():
    """Quality gate: the pipeline fails if a worse model is trained."""
    meta = joblib.load(MODEL_PATH)["metadata"]
    assert meta["test_accuracy"] >= 0.65
    assert meta["test_roc_auc"] >= 0.75
