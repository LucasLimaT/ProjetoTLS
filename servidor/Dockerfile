# Monta a imagem FastAPI a partir do lockfile do uv.
# A aplicação roda como usuário sem privilégios e o SQLite usa um volume
# separado. Certificados, estado local e segredos ficam fora da imagem.

FROM python:3.14.7-slim
COPY --from=ghcr.io/astral-sh/uv:0.12.5 /uv /usr/local/bin/uv
WORKDIR /cofre
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy PYTHONDONTWRITEBYTECODE=1
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project \
    && mkdir /dados \
    && chown 10001:10001 /dados \
    && chmod 700 /dados
COPY app/*.py ./app/
COPY app/web/ ./app/web/
USER 10001:10001
CMD ["/cofre/.venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--no-proxy-headers"]
