
"""Customer churn prediction API with Prometheus metrics and data drift monitoring.

Run locally with:
    uvicorn src.app.main:app --host 0.0.0.0 --port 8000
"""

import json
import logging
import os
import time
from collections import deque
from pathlib import Path
from threading import Lock
from typing import Literal

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from pydantic import BaseModel, Field

from src import schema

logger = logging.getLogger("churn.api")

MODEL_DIR = Path(os.getenv("MODEL_DIR", "models"))
MODEL_PATH = MODEL_DIR / "model.joblib"
METADATA_PATH = MODEL_DIR / "metadata.json"

# Reference dataset used to calculate data drift.
REFERENCE_DATA_FILE = Path(
    os.getenv("REFERENCE_DATA_FILE", "data/churn_v1.csv")
)

DRIFT_WINDOW_SIZE = int(os.getenv("DRIFT_WINDOW_SIZE", "100"))
DRIFT_THRESHOLD = float(os.getenv("DRIFT_THRESHOLD", "0.2"))

if DRIFT_WINDOW_SIZE < 10:
    raise ValueError("DRIFT_WINDOW_SIZE must be at least 10.")

if DRIFT_THRESHOLD <= 0:
    raise ValueError("DRIFT_THRESHOLD must be greater than zero.")

# Load model artifacts.
if not MODEL_PATH.is_file() or not METADATA_PATH.is_file():
    raise RuntimeError(
        f"Model artifacts are missing. Expected {MODEL_PATH} and {METADATA_PATH}. "
        "Run 'python -m src.train.train' or set MODEL_DIR."
    )

model = joblib.load(MODEL_PATH)
meta = json.loads(METADATA_PATH.read_text(encoding="utf-8"))

if not isinstance(meta, dict) or "model_version" not in meta:
    raise RuntimeError(
        f"Invalid model metadata in {METADATA_PATH}: "
        "'model_version' is required."
    )

if not hasattr(model, "predict_proba"):
    raise RuntimeError(
        f"Loaded model at {MODEL_PATH} does not implement predict_proba()."
    )

app = FastAPI(title="MLOps Churn API", version=str(meta["model_version"]))


# ---------------------------------------------------------------------
# Prometheus metrics
# ---------------------------------------------------------------------

REQUESTS = Counter(
    "http_requests_total",
    "HTTP requests",
    ["path", "status"],
)

LATENCY = Histogram(
    "http_request_duration_seconds",
    "Request latency",
    ["path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5),
)

PREDICTIONS = Histogram(
    "churn_prediction_probability",
    "Predicted churn probability",
    buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
)

DRIFT_PSI = Gauge(
    "churn_data_drift_psi",
    "Population Stability Index for each input feature",
    ["feature"],
)

DRIFT_DETECTED = Gauge(
    "churn_data_drift_detected",
    "Whether significant input data drift was detected (1=yes, 0=no)",
    ["feature"],
)

DRIFT_CHECKS = Counter(
    "churn_data_drift_checks_total",
    "Number of completed data drift checks",
)

DRIFT_WINDOW = Gauge(
    "churn_data_drift_window_size",
    "Number of prediction requests currently in the drift window",
)

DRIFT_AVAILABLE = Gauge(
    "churn_data_drift_available",
    "Whether the reference dataset is available (1=yes, 0=no)",
)


# ---------------------------------------------------------------------
# Request schema
# ---------------------------------------------------------------------

class Customer(BaseModel):
    tenure_months: int = Field(ge=0, le=120)
    monthly_charges: float = Field(gt=0, le=1000)
    contract: Literal["month-to-month", "one-year", "two-year"]
    internet_service: Literal["dsl", "fiber", "none"]
    support_calls: int = Field(ge=0, le=50)


# ---------------------------------------------------------------------
# Data drift setup
# ---------------------------------------------------------------------

reference_data: pd.DataFrame | None = None
numeric_bins: dict[str, np.ndarray] = {}
categorical_values: dict[str, list[str]] = {}

recent_predictions: deque[dict] = deque(maxlen=DRIFT_WINDOW_SIZE)
requests_since_check = 0
drift_lock = Lock()


def load_reference_data() -> None:
    """Load and validate the original training data as the drift baseline."""
    global reference_data

    if not REFERENCE_DATA_FILE.is_file():
        logger.warning(
            "Drift monitoring disabled: reference dataset not found at %s",
            REFERENCE_DATA_FILE,
        )
        DRIFT_AVAILABLE.set(0)
        return

    try:
        df = pd.read_csv(REFERENCE_DATA_FILE)
        df = schema.validate(df, need_target=False)
        reference_data = df[schema.FEATURES].copy()

        # Build stable numeric bin edges from the reference distribution.
        for feature in schema.NUMERIC:
            values = pd.to_numeric(
                reference_data[feature], errors="coerce"
            ).dropna().to_numpy(dtype=float)

            if len(values) == 0:
                raise ValueError(
                    f"Reference feature '{feature}' has no numeric values."
                )

            quantiles = np.linspace(0, 1, 11)
            edges = np.unique(np.quantile(values, quantiles))

            if len(edges) < 2:
                edges = np.array([-np.inf, np.inf])
            else:
                edges[0] = -np.inf
                edges[-1] = np.inf

            numeric_bins[feature] = edges

        # Include an OTHER bucket to detect unseen categories.
        for feature in schema.CATEGORICAL:
            values = (
                reference_data[feature]
                .dropna()
                .astype(str)
                .unique()
                .tolist()
            )
            categorical_values[feature] = sorted(set(values) | {"__OTHER__"})

        DRIFT_AVAILABLE.set(1)

        logger.info(
            "Drift reference data loaded: file=%s rows=%s",
            REFERENCE_DATA_FILE,
            len(reference_data),
        )

    except (ValueError, KeyError, OSError, pd.errors.ParserError):
        logger.exception("Could not load reference data for drift monitoring.")
        reference_data = None
        DRIFT_AVAILABLE.set(0)


def calculate_psi(
    reference_counts: np.ndarray,
    current_counts: np.ndarray,
) -> float:
    """Calculate Population Stability Index from two count distributions."""
    epsilon = 1e-6

    reference_pct = reference_counts.astype(float) + epsilon
    current_pct = current_counts.astype(float) + epsilon

    reference_pct /= reference_pct.sum()
    current_pct /= current_pct.sum()

    psi = np.sum(
        (current_pct - reference_pct)
        * np.log(current_pct / reference_pct)
    )

    return float(max(0.0, psi))


def numeric_psi(feature: str, current: pd.Series) -> float:
    """Calculate PSI for one numeric feature using reference-data bins."""
    reference_values = pd.to_numeric(
        reference_data[feature], errors="coerce"
    ).dropna().to_numpy(dtype=float)

    current_values = pd.to_numeric(
        current, errors="coerce"
    ).dropna().to_numpy(dtype=float)

    edges = numeric_bins[feature]

    reference_counts, _ = np.histogram(reference_values, bins=edges)
    current_counts, _ = np.histogram(current_values, bins=edges)

    return calculate_psi(reference_counts, current_counts)


def categorical_psi(feature: str, current: pd.Series) -> float:
    """Calculate PSI for one categorical feature."""
    categories = categorical_values[feature]

    reference_series = reference_data[feature].fillna("__MISSING__").astype(str)
    current_series = current.fillna("__MISSING__").astype(str)

    # Categories absent from the reference are grouped into OTHER.
    reference_series = reference_series.where(
        reference_series.isin(categories), "__OTHER__"
    )
    current_series = current_series.where(
        current_series.isin(categories), "__OTHER__"
    )

    reference_counts = (
        reference_series.value_counts()
        .reindex(categories, fill_value=0)
        .to_numpy()
    )

    current_counts = (
        current_series.value_counts()
        .reindex(categories, fill_value=0)
        .to_numpy()
    )

    return calculate_psi(reference_counts, current_counts)


def check_data_drift() -> None:
    """Calculate and publish PSI after each completed request window."""
    global requests_since_check

    if reference_data is None or len(recent_predictions) < DRIFT_WINDOW_SIZE:
        return

    current_data = pd.DataFrame(list(recent_predictions))

    for feature in schema.NUMERIC:
        score = numeric_psi(feature, current_data[feature])

        DRIFT_PSI.labels(feature=feature).set(score)
        DRIFT_DETECTED.labels(feature=feature).set(
            1 if score >= DRIFT_THRESHOLD else 0
        )

    for feature in schema.CATEGORICAL:
        score = categorical_psi(feature, current_data[feature])

        DRIFT_PSI.labels(feature=feature).set(score)
        DRIFT_DETECTED.labels(feature=feature).set(
            1 if score >= DRIFT_THRESHOLD else 0
        )

    DRIFT_CHECKS.inc()
    requests_since_check = 0

    logger.info(
        "Data drift check completed: window_size=%s threshold=%s",
        len(recent_predictions),
        DRIFT_THRESHOLD,
    )


def record_prediction_features(features: pd.DataFrame) -> None:
    """Add a successful prediction's input features to the drift window."""
    global requests_since_check

    if reference_data is None:
        return

    record = features.iloc[0][schema.FEATURES].to_dict()

    with drift_lock:
        recent_predictions.append(record)
        DRIFT_WINDOW.set(len(recent_predictions))

        requests_since_check += 1

        # Check when the first full window is collected, then every
        # additional full window of requests.
        if (
            len(recent_predictions) == DRIFT_WINDOW_SIZE
            and requests_since_check >= DRIFT_WINDOW_SIZE
        ):
            check_data_drift()


# Load the baseline once when the application starts.
load_reference_data()


# ---------------------------------------------------------------------
# HTTP middleware
# ---------------------------------------------------------------------

@app.middleware("http")
async def observe(request: Request, call_next):
    start = time.perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        path = request.url.path

        if path != "/metrics":
            LATENCY.labels(path).observe(time.perf_counter() - start)
            REQUESTS.labels(path, str(status_code)).inc()


# ---------------------------------------------------------------------
# API endpoints
# ---------------------------------------------------------------------

@app.get("/health")
def health():
    """Return service health and loaded model metadata."""
    return {
        "status": "ok",
        "drift_monitoring": reference_data is not None,
        "drift_window_size": DRIFT_WINDOW_SIZE,
        "drift_threshold": DRIFT_THRESHOLD,
        **meta,
    }


@app.post("/predict")
def predict(customer: Customer):
    """Predict churn and record input features for drift monitoring."""
    features = pd.DataFrame([customer.model_dump()])[schema.FEATURES]

    probability = float(model.predict_proba(features)[0, 1])

    if not 0.0 <= probability <= 1.0:
        raise RuntimeError(
            "The model returned a probability outside [0, 1]."
        )

    PREDICTIONS.observe(probability)

    # Only successful prediction inputs are added to the drift window.
    record_prediction_features(features)

    return {
        "churn_probability": round(probability, 3),
        "model_version": meta["model_version"],
    }


@app.get("/metrics")
def metrics():
    """Expose Prometheus metrics."""
    return Response(
        generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )
