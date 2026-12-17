FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt \
    && groupadd --gid 10002 dashboard \
    && useradd --uid 10002 \
       --gid 10002 \
       --home-dir /app \
       --no-create-home \
       --shell /usr/sbin/nologin dashboard

# Copy dashboard application
COPY --chown=10002:10002 . /app

# Run as non-root
USER 10002:10002

EXPOSE 8000

# Healthcheck
HEALTHCHECK --interval=30s \
    --timeout=5s \
    --start-period=10s \
    --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

# Production server
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-8000} --workers 1 --threads 2 --timeout 60 --access-logfile - --error-logfile - app:app"]
