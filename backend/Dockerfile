FROM python:3.13

COPY --from=docker.io/astral/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

COPY backend ./backend

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["sh", "-c", "cd backend && alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]