from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.ml.pipeline import features_dict_from_payload, get_pipeline
from app.models_db import TransactionRecord
from app.schemas import AIInsightRequest, AIInsightResponse, ScorePreviewRequest
from app.services.ai_insights import generate_fraud_summary

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/insight", response_model=AIInsightResponse)
async def ai_insight(
    body: AIInsightRequest,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_user),
) -> AIInsightResponse:
    """Natural-language fraud narrative using SHAP + optional OpenAI-compatible API."""
    pipe = get_pipeline()
    if not pipe.models:
        raise HTTPException(503, "Models not loaded")
    tr = (
        db.query(TransactionRecord)
        .filter(TransactionRecord.transaction_id == body.transaction_id)
        .first()
    )
    if not tr or not tr.features:
        raise HTTPException(404, "Transaction not found")
    fd = {k: float(v) for k, v in tr.features.items()}
    result = pipe.predict_vector(fd, tr.card_id, tr.merchant_id, db)
    x_scaled = result.pop("_x_scaled")
    top = pipe.explain_row(x_scaled)
    risk = {k: result[k] for k in ("fraud_probability", "anomaly_score", "graph_risk", "final_risk_score", "risk_level")}
    summary, provider = await generate_fraud_summary(body.transaction_id, risk, top)
    return AIInsightResponse(
        transaction_id=body.transaction_id, summary=summary, provider=provider
    )


@router.post("/score-preview")
def ai_score_preview(
    body: ScorePreviewRequest,
    _: str = Depends(get_current_user),
) -> dict:
    """Score arbitrary feature vector for integrations, bots, or external AI workflows."""
    pipe = get_pipeline()
    if not pipe.models:
        raise HTTPException(503, "Models not loaded")
    fd = body.features.model_dump()
    out = pipe.predict_vector(fd, body.card_id, body.merchant_id, db=None)
    out.pop("_x_scaled", None)
    return out
