# Multi-stage Dockerfile durci — utilisateur non-root, zéro secret, image minimale
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build
COPY pyproject.toml ./
COPY src/ ./src/
RUN python -m pip install --no-cache-dir --prefix=/install .

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    APP_ENV=dev \
    ENABLE_CHAOS=false

RUN groupadd --gid 10001 appgroup \
    && useradd --uid 10001 --gid appgroup --shell /usr/sbin/nologin --create-home appuser

WORKDIR /app
COPY --from=builder /install /usr/local
COPY --chown=10001:10001 src/ ./src/

USER 10001:10001
EXPOSE 8080

CMD ["python", "-m", "telemetry_api.main"]
