"""Wait for PostgreSQL, run Alembic migrations, train models if missing, start uvicorn."""
from __future__ import annotations

import os
import subprocess
import sys
import time

import psycopg2

BACKEND_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_models_dir = os.environ.get("MODELS_DIR", "models")
MODEL_MARKER = os.path.join(
    _models_dir if os.path.isabs(_models_dir) else os.path.join(BACKEND_ROOT, _models_dir),
    "random_forest.joblib",
)


def wait_db(url: str, attempts: int = 60) -> None:
    for _ in range(attempts):
        try:
            psycopg2.connect(url)
            print("PostgreSQL is up", flush=True)
            return
        except Exception:  # noqa: BLE001
            time.sleep(1)
    sys.exit("Timeout waiting for PostgreSQL")


def main() -> None:
    url = os.environ.get("DATABASE_URL", "postgresql://fraud:fraud@postgres:5432/fraud_db")
    env = {**os.environ, "DATABASE_URL": url}
    wait_db(url)
    print("Running database migrations (alembic upgrade head)...", flush=True)
    subprocess.check_call(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_ROOT,
        env=env,
    )
    if not os.path.isfile(MODEL_MARKER):
        print("Training models (first run)...", flush=True)
        subprocess.check_call(
            [sys.executable, "scripts/train_models.py"],
            cwd=BACKEND_ROOT,
            env=env,
        )
    subprocess.check_call(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
        ],
        cwd=BACKEND_ROOT,
        env=env,
    )


if __name__ == "__main__":
    main()
