FROM python:3.11-slim-bookworm

# Environment
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=5000 \
    MAX_UPLOAD_MB=10 \
    ORT_NUM_THREADS=1 \
    DATA_DIR=/app/data \
    MODEL_PATH=/app/models/mobilenetv2-12.onnx \
    LABELS_PATH=/app/models/imagenet_classes.txt

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .

RUN python -m pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Create non-root user
RUN groupadd --gid 10001 app \
    && useradd --uid 10001 \
       --gid 10001 \
       --home-dir /app \
       --no-create-home \
       --shell /usr/sbin/nologin app

# Copy application and AI model
COPY --chown=10001:10001 . /app

# Prepare persistent data directory
RUN mkdir -p /app/data \
    && chown -R 10001:10001 /app

# Run as non-root
USER 10001:10001

EXPOSE 5000

# Container healthcheck
HEALTHCHECK --interval=30s \
    --timeout=5s \
    --start-period=60s \
    --retries=3 \
    CMD python -c "import json,urllib.request; d=json.load(urllib.request.urlopen('http://127.0.0.1:5000/health',timeout=3)); assert d.get('status') == 'healthy' and d.get('model_ready') is True" || exit 1

# Production server: Gunicorn
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-5000} --workers ${GUNICORN_WORKERS:-1} --threads ${GUNICORN_THREADS:-2} --timeout ${GUNICORN_TIMEOUT:-120} --access-logfile - --error-logfile - app:app"]
