# Image durcie Chainguard Wolfi Distroless épinglée par digest immuable — 0 CVE HIGH/CRITICAL, 0 shell, UID 65532
FROM cgr.dev/chainguard/python@sha256:7a4e243d92ce8af16120ca813b7ce38df49cc2c1c1e90d7a605b32a7c12f9146

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    PORT=8080 \
    APP_ENV=dev \
    PLANNER_MODE=demo \
    VERTEX_LOCATION=europe-west9 \
    MODEL_NAME=gemini-3.8-flash \
    MAX_AGENT_STEPS=6 \
    MAX_OUTPUT_TOKENS=2048

WORKDIR /app
COPY --chown=0:65532 src/ ./src/

USER 65532:65532
EXPOSE 8080

ENTRYPOINT ["python", "-m", "sre_assistant.server"]
