# ─── LifeSphere AI — Dockerfile ──────────────────────────────────────────────
# Multi-stage build: keeps final image small and secure.

# Stage 1: Build dependencies
FROM python:3.12-slim AS builder

WORKDIR /build

# Install build tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir --target=/build/deps -r requirements.txt


# Stage 2: Final runtime image
FROM python:3.12-slim AS runtime

WORKDIR /app

# Non-root user for security
RUN useradd --create-home --shell /bin/bash appuser

# Copy installed dependencies from builder
COPY --from=builder /build/deps /usr/local/lib/python3.12/site-packages/

# Copy application source
COPY app/ ./app/

# Cloud Run passes PORT via environment variable
ENV PORT=8080
ENV PYTHONPATH=/app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Switch to non-root user
USER appuser

# Cloud Run health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:$PORT/health')"

EXPOSE $PORT

# Start FastAPI with uvicorn
# Cloud Run expects the app to listen on $PORT
CMD exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port $PORT \
    --workers 1 \
    --log-level info \
    --no-access-log
