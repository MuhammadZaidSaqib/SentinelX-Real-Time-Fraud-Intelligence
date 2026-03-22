"""
Train RandomForest + XGBoost + Autoencoder on credit card fraud data.
Place creditcard.csv in data/ or rely on synthetic fallback.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys

# Allow running as script from backend root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import get_settings
from app.ml.autoencoder import train_autoencoder_on_normal
from app.ml.ensemble import save_models, train_ensemble
from app.ml.feature_columns import FEATURE_COLUMNS
from app.ml.preprocess import load_or_generate_dataframe, smote_split_scale

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("train")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default=None, help="Path to creditcard.csv")
    args = parser.parse_args()
    settings = get_settings()
    os.makedirs(settings.models_dir, exist_ok=True)
    os.makedirs(settings.data_dir, exist_ok=True)

    csv_path = args.csv or os.path.join(settings.data_dir, "creditcard.csv")
    X_df, y = load_or_generate_dataframe(csv_path if os.path.isfile(csv_path) else None)
    X_tr, X_te, y_tr, y_te, scaler = smote_split_scale(X_df, y)

    rf, xgb = train_ensemble(X_tr, y_tr)
    path_rf = os.path.join(settings.models_dir, "random_forest.joblib")
    path_xgb = os.path.join(settings.models_dir, "xgboost.json")
    save_models(rf, xgb, path_rf, path_xgb)
    logger.info("Saved ensemble models")

    import joblib

    joblib.dump(scaler, os.path.join(settings.models_dir, "scaler.joblib"))

    X_all = X_df.values.astype("float32")
    X_all_s = scaler.transform(X_all)
    normal_mask = y == 0
    X_norm = X_all_s[normal_mask]
    ae, thr = train_autoencoder_on_normal(X_norm, epochs=20, batch_size=256)
    ae_path = os.path.join(settings.models_dir, "autoencoder.keras")
    ae.save(ae_path)
    with open(os.path.join(settings.models_dir, "ae_threshold.json"), "w", encoding="utf-8") as f:
        json.dump({"threshold": thr}, f)
    logger.info("Saved autoencoder, threshold=%s", thr)
    logger.info("Training complete. Models in %s", settings.models_dir)


if __name__ == "__main__":
    main()
