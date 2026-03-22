"""
Simulate real-time credit-card transactions into Kafka topic `transactions`.
Run: python -m app.kafka_app.producer
"""
from __future__ import annotations

import json
import logging
import os
import random
import time
import uuid

from kafka import KafkaProducer

from app.config import get_settings
from app.ml.feature_columns import FEATURE_COLUMNS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("kafka_producer")


def random_transaction() -> dict:
    rng = random.Random()
    feats = {c: rng.gauss(0, 1) for c in FEATURE_COLUMNS if c not in ("Time", "Amount")}
    feats["Time"] = rng.random() * 172792.0
    feats["Amount"] = abs(rng.lognormvariate(3, 1.2))
    if rng.random() < 0.08:
        for k in ["V1", "V2", "V3", "V4", "V5"]:
            feats[k] += rng.uniform(1.5, 3.0)
        feats["Amount"] *= rng.uniform(2.0, 6.0)
    return {
        "transaction_id": str(uuid.uuid4()),
        "card_id": f"card_{rng.randint(1, 400)}",
        "merchant_id": f"merch_{rng.randint(1, 120)}",
        "features": feats,
    }


def main() -> None:
    settings = get_settings()
    servers = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", settings.kafka_bootstrap_servers)
    producer = KafkaProducer(
        bootstrap_servers=servers.split(","),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        linger_ms=5,
    )
    topic = settings.kafka_topic_transactions
    logger.info("Publishing to %s @ %s", topic, servers)
    try:
        while True:
            msg = random_transaction()
            producer.send(topic, msg)
            time.sleep(0.15 + random.random() * 0.25)
    except KeyboardInterrupt:
        logger.info("Stopping producer")
    finally:
        producer.flush()
        producer.close()


if __name__ == "__main__":
    main()
