import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.logging_config import setup_logging
from app.ml.pipeline import get_pipeline
from app.routers import ai_routes, auth_routes, fraud_routes
from app.schemas import HealthResponse

setup_logging()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router)
app.include_router(fraud_routes.router)
app.include_router(ai_routes.router)


@app.on_event("startup")
def on_startup() -> None:
    # Schema is managed by Alembic (see migrations/ and scripts/entrypoint.py).
    loaded = get_pipeline().load()
    logger.info("Startup complete, models_loaded=%s", loaded)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        models_loaded=bool(get_pipeline().models),
    )
