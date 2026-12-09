# API + app web del centro de control (Cloud Run). Las partes A y B NO corren aquí:
# siguen en GitHub Actions.
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /bin/uv
WORKDIR /srv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --extra api --no-install-project

COPY config.yaml metas.yaml ./
COPY prompts ./prompts
COPY snooze ./snooze
COPY app ./app
RUN uv sync --frozen --no-dev --extra api

EXPOSE 8080
CMD ["/srv/.venv/bin/uvicorn", "snooze.api:app", "--host", "0.0.0.0", "--port", "8080"]
