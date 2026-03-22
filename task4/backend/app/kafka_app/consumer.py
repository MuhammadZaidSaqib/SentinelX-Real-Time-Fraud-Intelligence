"""
Kafka consumer: read `transactions`, score via ML pipeline, persist to PostgreSQL.
Run: python -m app.kafka_app.consumer
"""
from __future__ import annotations

import json
import logging
import os
import time
import uuid

from kafka import KafkaConsumer

from app.config import get_settings
from app.database import SessionLocal
from app.ml.pipeline import (
    features_dict_from_payload,
    get_pipeline,
    persist_transaction_and_prediction,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("kafka_consumer")


def process_message(payload: dict) -> None:
    pipe = get_pipeline()
    if not pipe.models:
        logger.warning("Models not loaded yet; skipping message")
        return
    tid = payload.get("transaction_id") or str(uuid.uuid4())
    card = payload.get("card_id", "unknown")
    merchant = payload.get("merchant_id", "unknown")
    feats = payload.get("features") or {}
    fd = features_dict_from_payload(feats)
    db = SessionLocal()
    try:
        t0 = time.perf_counter()
        result = pipe.predict_vector(fd, card, merchant, db)
        latency = (time.perf_counter() - t0) * 1000
        result["latency_ms"] = latency
        result.pop("_x_scaled", None)
        persist_transaction_and_prediction(
            db,
            tid,
            card,
            merchant,
            fd,
            result,
            raw_json=json.dumps(payload),
        )
        logger.info(
            "Processed %s level=%s latency_ms=%.1f",
            tid,
            result["risk_level"],
            latency,
        )
    except Exception as e:  # noqa: BLE001
        logger.exception("Failed processing %s: %s", tid, e)
        db.rollback()
    finally:
        db.close()


def main() -> None:
    settings = get_settings()
    servers = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", settings.kafka_bootstrap_servers)
    topic = settings.kafka_topic_transactions
    group = settings.kafka_consumer_group
    consumer = KafkaConsumer(
        topic,
        bootstrap_servers=servers.split(","),
        group_id=group,
        value_deserializer=lambda b: json.loads(b.decode("utf-8")),
        auto_offset_reset="latest",
        enable_auto_commit=True,
    )
    logger.info("Consuming topic=%s group=%s servers=%s", topic, group, servers)
    for _ in range(120):
        if get_pipeline().load():
            break
        logger.info("Waiting for trained models on shared volume...")
        time.sleep(2)
    else:
        logger.error("Models never became available; exiting")
        return
    for msg in consumer:
        try:
            process_message(msg.value)
        except Exception as e:  # noqa: BLE001
            logger.exception("Consumer loop error: %s", e)


if __name__ == "__main__":
    main()
