FROM python:3.11-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/models /app/data

EXPOSE 8000

ENV DATABASE_URL=postgresql://fraud:fraud@postgres:5432/fraud_db
ENV MODELS_DIR=/app/models
ENV DATA_DIR=/app/data
ENV KAFKA_BOOTSTRAP_SERVERS=kafka:29092

CMD ["python", "scripts/entrypoint.py"]
