# Stage 1: Builder
FROM python:3.12-slim-bookworm AS builder

WORKDIR /app

# Install uv
RUN pip install uv

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Sync dependencies (without installing project)
RUN uv sync --no-dev --no-install-project

# Stage 2: Final
FROM python:3.12-slim-bookworm AS final

WORKDIR /app

# Copy dependency files from builder
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY app/ app/
COPY data/ data/

# Create non-root user
RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app

USER appuser

# Create upload directory
RUN mkdir -p /app/data/uploads && \
    chown appuser:appuser /app/data/uploads

EXPOSE 8000

ENV PATH="/app/.venv/bin:$PATH"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]