import logging
from typing import Any

import numpy as np
import shap

logger = logging.getLogger(__name__)


class ShapExplainer:
    def __init__(self, rf_model, feature_names: list[str]):
        self.rf = rf_model
        self.feature_names = feature_names
        self._explainer: shap.TreeExplainer | None = None

    def _ensure(self) -> shap.TreeExplainer:
        if self._explainer is None:
            self._explainer = shap.TreeExplainer(self.rf)
        return self._explainer

    def top_features(self, X_row: np.ndarray, k: int = 8) -> list[dict[str, Any]]:
        X_row = X_row.reshape(1, -1)
        explainer = self._ensure()
        sv = explainer.shap_values(X_row)
        if isinstance(sv, list):
            sv = sv[1]
        sv = np.asarray(sv).flatten()
        order = np.argsort(np.abs(sv))[::-1][:k]
        return [
            {"feature": self.feature_names[i], "value": float(sv[i])}
            for i in order
        ]
