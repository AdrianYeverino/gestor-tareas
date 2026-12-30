# syntax=docker/dockerfile:1
FROM ghcr.io/astral-sh/uv:0.11.16 AS uv

FROM python:3.13-slim-bookworm AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    PATH="/opt/venv/bin:$PATH"
WORKDIR /app
COPY --from=uv /uv /usr/local/bin/uv
# Dependencies go before the code so that editing code does not reinstall them.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
RUN useradd --create-home --uid 1000 app

# Local development and CI: adds ruff.
FROM base AS dev
RUN uv sync --locked
COPY . .
USER app
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# Default target: what would run on a server.
FROM base AS prod
COPY . .
USER app
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2"]
