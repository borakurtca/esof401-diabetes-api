"""Train a small diabetes-risk classifier and save it to model/model.joblib.

Run:  python train.py
The saved file contains the scikit-learn pipeline plus metadata
(version, accuracy, feature names) that the API exposes at /model-info.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BASE = Path(__file__).parent
DATA = BASE / "data" / "diabetes.csv"
OUT = BASE / "model" / "model.joblib"

FEATURES = [
    "pregnancies", "glucose", "blood_pressure", "skin_thickness",
    "insulin", "bmi", "diabetes_pedigree", "age",
]
# In the Pima data set a value of 0 in these columns means "not measured".
ZERO_AS_MISSING = ["glucose", "blood_pressure", "skin_thickness", "insulin", "bmi"]
MODEL_VERSION = "1.0.0"


def main() -> None:
    df = pd.read_csv(DATA)
    df[ZERO_AS_MISSING] = df[ZERO_AS_MISSING].replace(0, np.nan)

    X, y = df[FEATURES], df["outcome"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    pipeline = Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
        ("clf", LogisticRegression(max_iter=1000)),
    ])
    pipeline.fit(X_train, y_train)

    acc = accuracy_score(y_test, pipeline.predict(X_test))
    auc = roc_auc_score(y_test, pipeline.predict_proba(X_test)[:, 1])

    metadata = {
        "model_name": "diabetes-logreg",
        "model_version": MODEL_VERSION,
        "algorithm": "LogisticRegression (median impute + standard scale)",
        "features": FEATURES,
        "test_accuracy": round(float(acc), 4),
        "test_roc_auc": round(float(auc), 4),
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
    }

    OUT.parent.mkdir(exist_ok=True)
    joblib.dump({"pipeline": pipeline, "metadata": metadata}, OUT)
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
