# python:3.14-slim. onnxruntime, which fastembed needs, has no Python 3.15 wheels yet.
FROM python:3.14-slim@sha256:930e1abba7c4e8f96ed93e8012c35d174d7732752731bbd5e8e757d7ec6f3966 AS base

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    FASTEMBED_CACHE_PATH=/opt/models \
    HF_HUB_OFFLINE=1

RUN pip install --no-cache-dir uv==0.13.7 && useradd --create-home app
WORKDIR /app
COPY pyproject.toml uv.lock ./

# Development: dev tools, code mounted from the host, reload on change.
FROM base AS dev
ENV COVERAGE_FILE=/tmp/.coverage RUFF_CACHE_DIR=/tmp/ruff MYPY_CACHE_DIR=/tmp/mypy
RUN uv sync --locked --no-install-project && uv cache clean
COPY scripts/fetch_model.py /tmp/fetch_model.py
RUN HF_HUB_OFFLINE=0 python /tmp/fetch_model.py && chown -R app /opt/models
COPY . .
RUN chown -R app /app
USER app
EXPOSE 4000
CMD ["sh", "entrypoint.dev.sh"]

# Runtime: what Cloud Run would run. No dev tools, no reload, model baked in.
FROM base AS runtime
RUN uv sync --locked --no-dev --no-install-project && uv cache clean && pip uninstall -y uv
COPY scripts/fetch_model.py /tmp/fetch_model.py
RUN HF_HUB_OFFLINE=0 python /tmp/fetch_model.py && rm /tmp/fetch_model.py
COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app
USER app
ENV PORT=8080
EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn --factory app.main:create_app --host 0.0.0.0 --port ${PORT} --no-access-log --timeout-graceful-shutdown 10"]
