from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str


class TransactionFeatures(BaseModel):
    """Feature vector aligned with creditcard.csv-style columns (Time + V1..V28 + Amount)."""

    Time: float = 0.0
    V1: float = 0.0
    V2: float = 0.0
    V3: float = 0.0
    V4: float = 0.0
    V5: float = 0.0
    V6: float = 0.0
    V7: float = 0.0
    V8: float = 0.0
    V9: float = 0.0
    V10: float = 0.0
    V11: float = 0.0
    V12: float = 0.0
    V13: float = 0.0
    V14: float = 0.0
    V15: float = 0.0
    V16: float = 0.0
    V17: float = 0.0
    V18: float = 0.0
    V19: float = 0.0
    V20: float = 0.0
    V21: float = 0.0
    V22: float = 0.0
    V23: float = 0.0
    V24: float = 0.0
    V25: float = 0.0
    V26: float = 0.0
    V27: float = 0.0
    V28: float = 0.0
    Amount: float = 0.0


class PredictRequest(BaseModel):
    transaction_id: str | None = None
    card_id: str = Field(default="card_unknown")
    merchant_id: str = Field(default="merchant_unknown")
    features: TransactionFeatures


class RiskOutput(BaseModel):
    fraud_probability: float
    anomaly_score: float
    graph_risk: float
    final_risk_score: float
    risk_level: str


class PredictResponse(RiskOutput):
    transaction_id: str
    latency_ms: float | None = None


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    transaction_id: str
    card_id: str
    merchant_id: str
    amount: float
    time_delta: float
    fraud_probability: float | None = None
    final_risk_score: float | None = None
    risk_level: str | None = None
    created_at: datetime


class GraphNode(BaseModel):
    id: str
    label: str
    risk: float
    degree: int
    suspicious: bool


class GraphEdge(BaseModel):
    source: str
    target: str
    weight: float


class FraudGraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    metrics: dict[str, Any]


class ShapFeatureContribution(BaseModel):
    feature: str
    value: float


class ExplainResponse(BaseModel):
    transaction_id: str
    fraud_probability: float
    top_features: list[ShapFeatureContribution]


class AIInsightRequest(BaseModel):
    transaction_id: str
    locale: str = "en"


class AIInsightResponse(BaseModel):
    transaction_id: str
    summary: str
    provider: str = "template"


class ScorePreviewRequest(BaseModel):
    card_id: str = "card_preview"
    merchant_id: str = "merchant_preview"
    features: TransactionFeatures


class HealthResponse(BaseModel):
    status: str
    models_loaded: bool
