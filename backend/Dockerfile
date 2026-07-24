FROM python:3.12-slim

WORKDIR /app

# System deps: libpq for asyncpg/psycopg build fallback, curl for the healthcheck.
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Applies migrations, then starts the API — one container, no separate migration job
# to orchestrate for this assessment's scope.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
