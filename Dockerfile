FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install Python dependencies first for better layer caching
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy application source (secrets, DBs, and runtime dirs excluded via .dockerignore)
COPY . .

# Ensure runtime directories exist
RUN mkdir -p /app/local_ai /app/nexus/data /app/output /app/reports /app/backups

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)" || exit 1

CMD ["uvicorn", "nexus.server:app", "--host", "0.0.0.0", "--port", "8000"]
