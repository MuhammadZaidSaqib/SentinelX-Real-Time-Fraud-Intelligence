import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers


def build_autoencoder(input_dim: int, latent: int = 12) -> keras.Model:
    inp = keras.Input(shape=(input_dim,))
    x = layers.Dense(64, activation="relu")(inp)
    x = layers.Dense(32, activation="relu")(x)
    encoded = layers.Dense(latent, activation="relu")(x)
    x = layers.Dense(32, activation="relu")(encoded)
    x = layers.Dense(64, activation="relu")(x)
    out = layers.Dense(input_dim, activation="linear")(x)
    return keras.Model(inp, out)


def train_autoencoder_on_normal(
    X_normal_scaled: np.ndarray, epochs: int = 25, batch_size: int = 256
) -> tuple[keras.Model, float]:
    """Train reconstruction on normal-only data; return model and threshold at 99th percentile error."""
    tf.keras.utils.set_random_seed(42)
    model = build_autoencoder(X_normal_scaled.shape[1])
    model.compile(optimizer=keras.optimizers.Adam(1e-3), loss="mse")
    model.fit(
        X_normal_scaled,
        X_normal_scaled,
        epochs=epochs,
        batch_size=batch_size,
        verbose=0,
        validation_split=0.1,
    )
    recon = model.predict(X_normal_scaled, verbose=0)
    err = np.mean(np.square(X_normal_scaled - recon), axis=1)
    threshold = float(np.percentile(err, 99))
    return model, threshold


def anomaly_scores(model: keras.Model, X: np.ndarray) -> np.ndarray:
    recon = model.predict(X, verbose=0)
    return np.mean(np.square(X - recon), axis=1)


def normalize_anomaly(raw: np.ndarray, threshold: float) -> np.ndarray:
    """Map raw MSE to [0,1] with soft cap at 3x threshold."""
    cap = max(threshold * 3, 1e-6)
    return np.clip(raw / cap, 0.0, 1.0).astype(np.float32)
