import numpy as np


def risk_level(score: float) -> str:
    if score < 0.35:
        return "LOW"
    if score < 0.65:
        return "MEDIUM"
    return "HIGH"


def combine_scores(ml_prob: float, anomaly_norm: float, graph_risk: float) -> float:
    """Weighted fusion into [0,1]."""
    return float(
        np.clip(0.5 * ml_prob + 0.35 * anomaly_norm + 0.15 * graph_risk, 0.0, 1.0)
    )
