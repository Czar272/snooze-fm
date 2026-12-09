# API + app web del centro de control (Cloud Run). Las partes A y B NO corren aquí:
# siguen en GitHub Actions.

# 1) La app web (React + Vite) → app/dist
FROM node:22-slim AS web
WORKDIR /web
COPY app/package.json app/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY app/ ./
RUN npm run build

# 2) La API (FastAPI) que sirve /api y la app
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /bin/uv
WORKDIR /srv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --extra api --no-install-project

COPY config.yaml metas.yaml ./
COPY prompts ./prompts
COPY snooze ./snooze
RUN uv sync --frozen --no-dev --extra api
COPY --from=web /web/dist ./app/dist

EXPOSE 8080
CMD ["/srv/.venv/bin/uvicorn", "snooze.api:app", "--host", "0.0.0.0", "--port", "8080"]
