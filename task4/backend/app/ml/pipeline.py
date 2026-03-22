from __future__ import annotations

import json
import logging
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any

import joblib
import numpy as np
import tensorflow as tf
from sqlalchemy.orm import Session

from app.config import get_settings
from app.ml.autoencoder import anomaly_scores, normalize_anomaly
from app.ml.ensemble import ensemble_proba, load_models as load_ensemble_models
from app.ml.explainability import ShapExplainer
from app.ml.feature_columns import FEATURE_COLUMNS
from app.ml.graph_analysis import graph_risk_scores, transaction_graph_risk
from app.ml.risk_engine import combine_scores, risk_level
from app.models_db import GraphEdgeRecord, PredictionRecord, TransactionRecord

logger = logging.getLogger(__name__)
settings = get_settings()


@dataclass
class LoadedModels:
    rf: Any
    xgb: Any
    ae: tf.keras.Model
    ae_threshold: float
    scaler: Any
    shap_explainer: ShapExplainer | None = None


class FraudPipeline:
    def __init__(self) -> None:
        self.models: LoadedModels | None = None
        self._graph_cache: dict[str, float] = {}
        self._last_graph_refresh: float = 0.0

    def load(self) -> bool:
        d = settings.models_dir
        paths = {
            "rf": os.path.join(d, "random_forest.joblib"),
            "xgb": os.path.join(d, "xgboost.json"),
            "ae": os.path.join(d, "autoencoder.keras"),
            "ae_thr": os.path.join(d, "ae_threshold.json"),
            "scaler": os.path.join(d, "scaler.joblib"),
        }
        if not all(os.path.exists(p) for p in paths.values()):
            logger.warning("Model artifacts missing under %s", d)
            return False
        rf, xgb = load_ensemble_models(paths["rf"], paths["xgb"])
        ae = tf.keras.models.load_model(paths["ae"], compile=False)
        with open(paths["ae_thr"], encoding="utf-8") as f:
            thr = float(json.load(f)["threshold"])
        scaler = joblib.load(paths["scaler"])
        self.models = LoadedModels(
            rf=rf,
            xgb=xgb,
            ae=ae,
            ae_threshold=thr,
            scaler=scaler,
            shap_explainer=ShapExplainer(rf, FEATURE_COLUMNS),
        )
        logger.info("ML models loaded from %s", d)
        return True

    def refresh_graph_cache(self, db: Session) -> None:
        now = time.time()
        if now - self._last_graph_refresh < 5.0 and self._graph_cache:
            return
        rows = (
            db.query(GraphEdgeRecord.src_node, GraphEdgeRecord.dst_node, GraphEdgeRecord.weight)
            .order_by(GraphEdgeRecord.id.desc())
            .limit(5000)
            .all()
        )
        from app.ml.graph_analysis import build_graph_from_edges

        edges = [(r[0], r[1], float(r[2])) for r in rows]
        G = build_graph_from_edges(edges)
        self._graph_cache = graph_risk_scores(G)
        self._last_graph_refresh = now

    def predict_vector(
        self,
        features: dict[str, float],
        card_id: str,
        merchant_id: str,
        db: Session | None,
    ) -> dict[str, Any]:
        if not self.models:
            raise RuntimeError("Models not loaded")
        t0 = time.perf_counter()
        x = np.array([[features[c] for c in FEATURE_COLUMNS]], dtype=np.float32)
        x_s = self.models.scaler.transform(x)
        ml_p = float(ensemble_proba(self.models.rf, self.models.xgb, x_s)[0])
        raw_ae = float(anomaly_scores(self.models.ae, x_s)[0])
        anom = float(
            normalize_anomaly(np.array([raw_ae]), self.models.ae_threshold)[0]
        )
        graph_r = 0.0
        if db is not None:
            self.refresh_graph_cache(db)
            graph_r = transaction_graph_risk(card_id, merchant_id, self._graph_cache)
        final = combine_scores(ml_p, anom, graph_r)
        level = risk_level(final)
        latency_ms = (time.perf_counter() - t0) * 1000
        return {
            "fraud_probability": ml_p,
            "anomaly_score": anom,
            "graph_risk": graph_r,
            "final_risk_score": final,
            "risk_level": level,
            "latency_ms": latency_ms,
            "_x_scaled": x_s,
        }

    def explain_row(self, x_scaled: np.ndarray) -> list[dict[str, Any]]:
        if not self.models or not self.models.shap_explainer:
            return []
        return self.models.shap_explainer.top_features(x_scaled)


_pipeline: FraudPipeline | None = None


def get_pipeline() -> FraudPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = FraudPipeline()
        _pipeline.load()
    return _pipeline


def features_dict_from_payload(data: dict[str, Any]) -> dict[str, float]:
    out = {c: float(data.get(c, 0.0)) for c in FEATURE_COLUMNS}
    return out


def persist_transaction_and_prediction(
    db: Session,
    transaction_id: str,
    card_id: str,
    merchant_id: str,
    features: dict[str, float],
    result: dict[str, Any],
    raw_json: str | None = None,
) -> None:
    tr = TransactionRecord(
        transaction_id=transaction_id,
        card_id=card_id,
        merchant_id=merchant_id,
        amount=features.get("Amount", 0.0),
        time_delta=features.get("Time", 0.0),
        features=features,
        raw_payload=raw_json,
    )
    db.add(tr)
    pr = PredictionRecord(
        transaction_id=transaction_id,
        fraud_probability=result["fraud_probability"],
        anomaly_score=result["anomaly_score"],
        graph_risk=result["graph_risk"],
        final_risk_score=result["final_risk_score"],
        risk_level=result["risk_level"],
        latency_ms=result.get("latency_ms"),
    )
    db.add(pr)
    ge = GraphEdgeRecord(
        src_node=card_id,
        dst_node=merchant_id,
        transaction_id=transaction_id,
        weight=float(features.get("Amount", 1.0)),
    )
    db.add(ge)
    db.commit()


def new_transaction_id() -> str:
    return str(uuid.uuid4())
