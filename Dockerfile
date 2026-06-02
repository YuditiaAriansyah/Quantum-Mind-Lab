# Quantum Mind - Dockerfile for Google Cloud Run

# Use Python 3.11 runtime
FROM python:3.11-slim

# Set environment variables
ENV PORT=8080
ENV FLASK_APP=app.py
ENV FLASK_ENV=production
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV APP_BASE_DIR=/app

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY web_app/ ./web_app/
COPY src/ ./src/

# Copy data files - use web_app/data/raw since files exist there
COPY web_app/data/ ./web_app/data/

# Debug: verify data files exist
RUN ls -laR /app/web_app/data/ || echo "Data directory not found"

# Create models directory
RUN mkdir -p /app/web_app/models

# Expose port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/api/health')" || exit 1

# Run the application
CMD ["python", "-m", "gunicorn", "--bind", ":8080", "--workers", "2", "--threads", "4", "web_app.app:app"]
