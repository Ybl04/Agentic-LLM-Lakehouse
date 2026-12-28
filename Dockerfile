FROM python:3.11-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.6 /uv /uvx /bin/
WORKDIR /workspace
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    PYTHONPATH=/workspace/src \
    PYTHONDONTWRITEBYTECODE=1
COPY pyproject.toml uv.lock ./
RUN uv sync --locked
CMD ["uv", "run", "--locked", "python", "-m", "unittest", "discover", "-s", "tests", "-v"]
