import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier


def train_ensemble(
    X_train: np.ndarray, y_train: np.ndarray, random_state: int = 42
) -> tuple[RandomForestClassifier, XGBClassifier]:
    rf = RandomForestClassifier(
        n_estimators=120,
        max_depth=12,
        class_weight="balanced_subsample",
        random_state=random_state,
        n_jobs=-1,
    )
    xgb = XGBClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.9,
        colsample_bytree=0.9,
        random_state=random_state,
        eval_metric="logloss",
    )
    rf.fit(X_train, y_train)
    xgb.fit(X_train, y_train)
    return rf, xgb


def ensemble_proba(rf: RandomForestClassifier, xgb: XGBClassifier, X: np.ndarray) -> np.ndarray:
    p_rf = rf.predict_proba(X)[:, 1]
    p_xgb = xgb.predict_proba(X)[:, 1]
    return (p_rf + p_xgb) / 2.0


def save_models(rf, xgb, path_rf: str, path_xgb: str) -> None:
    joblib.dump(rf, path_rf)
    xgb.save_model(path_xgb)


def load_models(path_rf: str, path_xgb: str) -> tuple[RandomForestClassifier, XGBClassifier]:
    rf = joblib.load(path_rf)
    xgb = XGBClassifier()
    xgb.load_model(path_xgb)
    return rf, xgb
