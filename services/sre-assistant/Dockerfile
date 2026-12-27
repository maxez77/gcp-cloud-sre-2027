# Multi-stage Dockerfile durci — utilisateur non-root, zéro secret, auth Vertex AI via IAM/ADC uniquement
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
    VERTEX_LOCATION=europe-west9 \
    MAX_AGENT_STEPS=6 \
    MAX_OUTPUT_TOKENS=2048

RUN groupadd --gid 10002 appgroup \
    && useradd --uid 10002 --gid appgroup --shell /usr/sbin/nologin --create-home appuser

WORKDIR /app
COPY --from=builder /install /usr/local
COPY --chown=10002:10002 src/ ./src/

USER 10002:10002
EXPOSE 8080

CMD ["python", "-m", "sre_assistant.cli"]
