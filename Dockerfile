FROM python:3.12-slim

# No .pyc files, unbuffered logs (visible immediately in `docker logs`), no pip cache in the image
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    APP_NAME=taskflow-api \
    APP_VERSION=1.0.0 \
    LOG_LEVEL=INFO

WORKDIR /app

# Dedicated unprivileged user (numeric UID so Kubernetes can verify runAsNonRoot)
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser

# Dependencies first: this layer stays cached as long as requirements.txt is unchanged
COPY requirements.txt .
RUN pip install -r requirements.txt

# Application code last (changes most often)
COPY app/ ./app/

USER 10001
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]

# Single process on purpose: tasks are stored in memory
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
