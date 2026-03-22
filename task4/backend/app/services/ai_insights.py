"""
Optional OpenAI-compatible API for natural-language fraud summaries.
Falls back to deterministic text from SHAP + risk scores when no API key.
"""
from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


async def generate_fraud_summary(
    transaction_id: str,
    risk: dict[str, Any],
    top_features: list[dict[str, Any]],
) -> tuple[str, str]:
    settings = get_settings()
    if not settings.openai_api_key:
        return _template_summary(risk, top_features), "template"

    prompt = (
        "You are a fraud analyst. In 3-5 short bullet points, explain why this "
        "transaction might be risky. Use the scores and SHAP-style feature hints.\n\n"
        f"transaction_id: {transaction_id}\n"
        f"fraud_probability: {risk.get('fraud_probability')}\n"
        f"anomaly_score: {risk.get('anomaly_score')}\n"
        f"graph_risk: {risk.get('graph_risk')}\n"
        f"final_risk_score: {risk.get('final_risk_score')}\n"
        f"risk_level: {risk.get('risk_level')}\n"
        f"top_features: {top_features}\n"
    )
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                f"{settings.openai_base_url.rstrip('/')}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.openai_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.openai_model,
                    "messages": [
                        {"role": "system", "content": "Be concise and professional."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.3,
                },
            )
            r.raise_for_status()
            data = r.json()
            text = data["choices"][0]["message"]["content"].strip()
            return text, "openai"
    except Exception as e:  # noqa: BLE001
        logger.warning("AI insight failed, using template: %s", e)
        return _template_summary(risk, top_features), "template"


def _template_summary(risk: dict[str, Any], top_features: list[dict[str, Any]]) -> str:
    feats = ", ".join(f"{x['feature']} ({x['value']:+.3f})" for x in top_features[:5])
    return (
        f"Risk level {risk.get('risk_level')} with final score {risk.get('final_risk_score', 0):.3f}. "
        f"ML probability {risk.get('fraud_probability', 0):.3f}, "
        f"autoencoder anomaly {risk.get('anomaly_score', 0):.3f}, "
        f"graph signal {risk.get('graph_risk', 0):.3f}. "
        f"Largest SHAP contributions: {feats}."
    )
