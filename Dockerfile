# The web app as a public demo: visitors bring their own API keys; no language model runs here.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng poppler-utils \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -e ".[web]"
ENV FORGE_PUBLIC=1 FORGE_LOW_MEMORY=1 MALLOC_ARENA_MAX=2 OMP_NUM_THREADS=1 PYTHONUNBUFFERED=1
# fetch the small search model while building, so the first visitor does not wait for it
RUN python -c "from forgeai.retrieval.index import embedder; embedder()"
CMD ["forge", "ui"]
