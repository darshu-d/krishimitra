FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv/backend

# Optional extras: "postgres", "embeddings", "voice", "leaf" (comma separated).
ARG EXTRAS=postgres,voice,leaf
COPY backend/pyproject.toml ./
COPY backend/app ./app
RUN pip install ".[${EXTRAS}]"

COPY data /srv/data
COPY models /srv/models

ENV KM_ADVISORIES_DIR=/srv/data/advisories \
    KM_LEAF_MODEL_PATH=/srv/models/mmnet.tflite \
    KM_LEAF_LABELS_PATH=/srv/models/labels.json

RUN useradd --create-home app && chown -R app /srv
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
