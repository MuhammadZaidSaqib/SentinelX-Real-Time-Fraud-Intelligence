from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, WebSocket
from sqlalchemy import desc, func
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.auth import decode_token, get_current_user
from app.database import get_db
from app.ml.graph_analysis import build_graph_from_edges, graph_payload, graph_risk_scores
from app.ml.pipeline import (
    features_dict_from_payload,
    get_pipeline,
    new_transaction_id,
    persist_transaction_and_prediction,
)
from app.models_db import GraphEdgeRecord, PredictionRecord, TransactionRecord
from app.schemas import (
    ExplainResponse,
    FraudGraphResponse,
    GraphEdge,
    GraphNode,
    PredictRequest,
    PredictResponse,
    ShapFeatureContribution,
    TransactionOut,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="", tags=["fraud"])


@router.post("/predict", response_model=PredictResponse)
def predict(
    body: PredictRequest,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_user),
) -> PredictResponse:
    pipe = get_pipeline()
    if not pipe.models:
        raise HTTPException(503, "Models not loaded; run training script")
    tid = body.transaction_id or new_transaction_id()
    feats = body.features.model_dump()
    fd = features_dict_from_payload(feats)
    raw = json.dumps({"transaction_id": tid, **feats})
    result = pipe.predict_vector(fd, body.card_id, body.merchant_id, db)
    x_scaled = result.pop("_x_scaled", None)
    persist_transaction_and_prediction(
        db, tid, body.card_id, body.merchant_id, fd, result, raw_json=raw
    )
    return PredictResponse(
        transaction_id=tid,
        fraud_probability=result["fraud_probability"],
        anomaly_score=result["anomaly_score"],
        graph_risk=result["graph_risk"],
        final_risk_score=result["final_risk_score"],
        risk_level=result["risk_level"],
        latency_ms=result.get("latency_ms"),
    )


@router.get("/transactions", response_model=list[TransactionOut])
def list_transactions(
    limit: int = 100,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_user),
) -> list[TransactionOut]:
    rows = (
        db.query(TransactionRecord, PredictionRecord)
        .outerjoin(
            PredictionRecord,
            TransactionRecord.transaction_id == PredictionRecord.transaction_id,
        )
        .order_by(desc(TransactionRecord.id))
        .limit(min(limit, 500))
        .all()
    )
    out: list[TransactionOut] = []
    for tr, pr in rows:
        out.append(
            TransactionOut(
                transaction_id=tr.transaction_id,
                card_id=tr.card_id,
                merchant_id=tr.merchant_id,
                amount=tr.amount,
                time_delta=tr.time_delta,
                fraud_probability=pr.fraud_probability if pr else None,
                final_risk_score=pr.final_risk_score if pr else None,
                risk_level=pr.risk_level if pr else None,
                created_at=tr.created_at,
            )
        )
    return out


@router.get("/fraud-graph", response_model=FraudGraphResponse)
def fraud_graph(
    db: Session = Depends(get_db),
    _: str = Depends(get_current_user),
) -> FraudGraphResponse:
    rows = (
        db.query(GraphEdgeRecord.src_node, GraphEdgeRecord.dst_node, GraphEdgeRecord.weight)
        .order_by(desc(GraphEdgeRecord.id))
        .limit(3000)
        .all()
    )
    edges_tuples = [(r[0], r[1], float(r[2])) for r in rows]
    G = build_graph_from_edges(edges_tuples)
    risks = graph_risk_scores(G)
    nodes_raw, edges_raw, metrics = graph_payload(G, risks)
    return FraudGraphResponse(
        nodes=[GraphNode(**n) for n in nodes_raw],
        edges=[GraphEdge(**e) for e in edges_raw],
        metrics=metrics,
    )


@router.get("/explain/{transaction_id}", response_model=ExplainResponse)
def explain(
    transaction_id: str,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_user),
) -> ExplainResponse:
    pipe = get_pipeline()
    if not pipe.models:
        raise HTTPException(503, "Models not loaded")
    tr = (
        db.query(TransactionRecord)
        .filter(TransactionRecord.transaction_id == transaction_id)
        .first()
    )
    if not tr or not tr.features:
        raise HTTPException(404, "Transaction not found")
    fd = {k: float(v) for k, v in tr.features.items()}
    result = pipe.predict_vector(fd, tr.card_id, tr.merchant_id, db)
    x_scaled = result.pop("_x_scaled")
    top = pipe.explain_row(x_scaled)
    pr = (
        db.query(PredictionRecord)
        .filter(PredictionRecord.transaction_id == transaction_id)
        .first()
    )
    fraud_p = pr.fraud_probability if pr else result["fraud_probability"]
    return ExplainResponse(
        transaction_id=transaction_id,
        fraud_probability=float(fraud_p),
        top_features=[ShapFeatureContribution(**x) for x in top],
    )


def _latest_transactions_since(db: Session, after_id: int) -> tuple[list[dict[str, Any]], int]:
    q = (
        db.query(TransactionRecord, PredictionRecord)
        .outerjoin(
            PredictionRecord,
            TransactionRecord.transaction_id == PredictionRecord.transaction_id,
        )
        .filter(TransactionRecord.id > after_id)
        .order_by(TransactionRecord.id.asc())
        .limit(50)
        .all()
    )
    items = []
    max_id = after_id
    for tr, pr in q:
        max_id = max(max_id, tr.id)
        items.append(
            {
                "type": "transaction",
                "transaction_id": tr.transaction_id,
                "card_id": tr.card_id,
                "merchant_id": tr.merchant_id,
                "amount": tr.amount,
                "risk_level": pr.risk_level if pr else None,
                "final_risk_score": pr.final_risk_score if pr else None,
            }
        )
    return items, max_id


@router.websocket("/ws/stream")
async def websocket_stream(websocket: WebSocket) -> None:
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4401)
        return
    try:
        decode_token(token)
    except Exception:  # noqa: BLE001
        await websocket.close(code=4401)
        return

    await websocket.accept()

    def max_tx_id() -> int:
        from app.database import SessionLocal

        s = SessionLocal()
        try:
            v = s.query(func.max(TransactionRecord.id)).scalar()
            return int(v or 0)
        finally:
            s.close()

    last_id = await run_in_threadpool(max_tx_id)

    def fetch_since(after: int) -> tuple[list[dict[str, Any]], int]:
        from app.database import SessionLocal

        s = SessionLocal()
        try:
            return _latest_transactions_since(s, after)
        finally:
            s.close()

    try:
        while True:
            items, new_max = await run_in_threadpool(fetch_since, last_id)
            for it in items:
                await websocket.send_json(it)
            if new_max > last_id:
                last_id = new_max
            await asyncio.sleep(0.4)
    except WebSocketDisconnect:
        logger.info("WS client disconnected")
