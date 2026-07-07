# Stage 1: Build dependencies
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir --user -r requirements.txt

# Stage 2: Runtime image
FROM python:3.11-slim AS runner

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

RUN groupadd -g 10003 aisep_worker && \
    useradd -u 10003 -g aisep_worker -s /bin/bash -m aisep_worker

RUN chown -R aisep_worker:aisep_worker /app
USER 10003

COPY --chown=aisep_worker:aisep_worker . .

ENV PYTHONUNBUFFERED=1

HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD celery -A app.workers.celery_app inspect ping || exit 1

STOPSIGNAL SIGTERM

CMD ["celery", "-A", "app.workers.celery_app", "worker", "--loglevel=info", "-Q", "default,git-sync,ai-reviews,qa-runners"]
