# MSGI One — Reproducible Linux/Docker Backend Verification & Deployment Image
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies for psycopg / asyncpg / cryptography
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
COPY src ./src

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir . "uuid-utils>=0.12.0,<1.0" \
    && pip check

EXPOSE 8000
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
