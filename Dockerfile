FROM python:3.11-slim

LABEL org.openenv.hackathon="2026"
LABEL org.openenv.task="sql-optimizer"
LABEL org.openenv.compliant="true"
LABEL maintainer="OpenEnv"

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create templates directory
RUN mkdir -p templates

# Environment variables
ENV PORT=7860
ENV HOST=0.0.0.0

EXPOSE 7860

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:7860/health || exit 1

# Run with gunicorn for production
RUN pip install gunicorn==12.0.0

# Use gunicorn for better performance
CMD ["gunicorn", "--bind", "0.0.0.0:7860", "--workers", "2", "--threads", "4", "app:app"]
