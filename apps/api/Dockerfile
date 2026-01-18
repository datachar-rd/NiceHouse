# NiceHouse RD API Dockerfile
# Multi-stage build for optimized production image
# Using ECR Public to avoid Docker Hub rate limits

ARG PYTHON_VERSION=3.11
FROM public.ecr.aws/docker/library/python:${PYTHON_VERSION}-slim as base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_DEFAULT_TIMEOUT=100

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libpq-dev \
    libgdal-dev \
    gdal-bin \
    libmagic1 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Create app user
RUN groupadd -r app && useradd -r -g app app

# Set work directory
WORKDIR /app

# Development stage
FROM base as development

# Install Poetry
RUN pip install poetry==1.8.2

# Configure Poetry
ENV POETRY_NO_INTERACTION=1 \
    POETRY_VENV_IN_PROJECT=0 \
    POETRY_CACHE_DIR=/tmp/poetry_cache \
    POETRY_VIRTUALENVS_CREATE=false

# Copy Poetry files
COPY pyproject.toml poetry.lock* ./

# Ensure lock file matches pyproject (handles mismatch errors)
RUN poetry lock --no-update || poetry lock

# Install dependencies (without installing the project itself)
RUN poetry install --with dev --no-root && rm -rf $POETRY_CACHE_DIR

# Copy source code
COPY . .

# Install the project itself
RUN poetry install --with dev && rm -rf $POETRY_CACHE_DIR

# Change ownership to app user BEFORE switching user
RUN chown -R app:app /app
USER app

# Expose port
EXPOSE 8000

# Development command
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# Production stage (simplified for App Runner)
FROM base as production

# Install Poetry
RUN pip install poetry==1.8.2

# Configure Poetry
ENV POETRY_NO_INTERACTION=1 \
    POETRY_VENV_IN_PROJECT=0 \
    POETRY_CACHE_DIR=/tmp/poetry_cache \
    POETRY_VIRTUALENVS_CREATE=false

# Copy Poetry files
COPY pyproject.toml poetry.lock ./

# Install production dependencies
RUN poetry install --only=main --no-root && rm -rf $POETRY_CACHE_DIR

# Copy source code
COPY . .

# Install the project
RUN poetry install --only=main && rm -rf $POETRY_CACHE_DIR

# Create necessary directories and set permissions
RUN mkdir -p /app/logs /app/tmp && \
    chown -R app:app /app

# Switch to app user
USER app

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expose port
EXPOSE 8000

# Production command with Gunicorn
CMD ["python", "-m", "gunicorn", "app.main:app", "-w", "2", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000", "--access-logfile", "-", "--error-logfile", "-", "--log-level", "debug", "--preload"]

# Labels for metadata
LABEL maintainer="NiceHouse Team <dev@nicehouse.do>" \
      version="1.0.0" \
      description="NiceHouse RD API - Real Estate Marketplace Backend"
