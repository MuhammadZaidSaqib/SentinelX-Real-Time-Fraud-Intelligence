import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from app.ml.feature_columns import FEATURE_COLUMNS


def load_or_generate_dataframe(csv_path: str | None) -> tuple[pd.DataFrame, np.ndarray]:
    if csv_path:
        try:
            df = pd.read_csv(csv_path)
            if "Class" not in df.columns:
                raise ValueError("CSV must contain Class column")
            y = df["Class"].values
            X = df[FEATURE_COLUMNS].values.astype(np.float32)
            return pd.DataFrame(X, columns=FEATURE_COLUMNS), y
        except FileNotFoundError:
            pass
    return _synthetic_fraud_data()


def _synthetic_fraud_data(n_normal: int = 20000, n_fraud: int = 400) -> tuple[pd.DataFrame, np.ndarray]:
    rng = np.random.default_rng(42)
    Xn = rng.standard_normal((n_normal, len(FEATURE_COLUMNS))).astype(np.float32)
    Xn[:, -1] = np.abs(rng.lognormal(3, 1, n_normal)).astype(np.float32)
    Xf = rng.standard_normal((n_fraud, len(FEATURE_COLUMNS))).astype(np.float32)
    Xf[:, :5] += 1.2
    Xf[:, -1] = np.abs(rng.lognormal(5, 1.2, n_fraud)).astype(np.float32)
    X = np.vstack([Xn, Xf])
    y = np.concatenate([np.zeros(n_normal), np.ones(n_fraud)])
    perm = rng.permutation(len(y))
    return pd.DataFrame(X[perm], columns=FEATURE_COLUMNS), y[perm]


def smote_split_scale(
    X: pd.DataFrame, y: np.ndarray, test_size: float = 0.2, random_state: int = 42
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, StandardScaler]:
    X_train, X_test, y_train, y_test = train_test_split(
        X.values, y, test_size=test_size, random_state=random_state, stratify=y
    )
    smote = SMOTE(random_state=random_state)
    X_tr, y_tr = smote.fit_resample(X_train, y_train)
    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_tr)
    X_te_s = scaler.transform(X_test)
    return X_tr_s, X_te_s, y_tr, y_test, scaler
