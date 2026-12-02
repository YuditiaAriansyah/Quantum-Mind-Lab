# Quantum Mind - Dockerfile for Hugging Face Spaces (Docker SDK)
# Also runs anywhere Docker runs: docker build -t quantum-mind . && docker run -p 8080:8080 quantum-mind

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

# Spaces run the container as UID 1000; the app writes its SQLite DB,
# backups, logs and model registry under web_app/, so that user must own it.
RUN useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH"
WORKDIR /home/user/app

COPY --chown=user web_app/requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

COPY --chown=user web_app/ ./web_app/

# app.py imports sibling modules (database, constants, ...), so run from web_app/
WORKDIR /home/user/app/web_app

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')" || exit 1

# One worker: SQLite file + in-memory rate limiter + model loaded at import
# stay consistent; threads handle concurrency.
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "1", "--threads", "4", "--timeout", "120", "app:app"]
