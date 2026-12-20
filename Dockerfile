FROM node:22-bookworm-slim AS web
WORKDIR /ui
ENV NEXT_TELEMETRY_DISABLED=1
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm AS wheels
WORKDIR /build
RUN apt-get update && apt-get install -y --no-install-recommends build-essential git && rm -rf /var/lib/apt/lists/*
ENV CMAKE_ARGS="-DGGML_NATIVE=OFF -DGGML_AVX512=OFF -DGGML_AVX2=OFF -DGGML_FMA=OFF -DGGML_F16C=OFF -DLLAMA_CURL=OFF -DCMAKE_POLICY_VERSION_MINIMUM=3.5" CMAKE_BUILD_PARALLEL_LEVEL=2
RUN pip wheel --no-deps --wheel-dir=/wheels llama-cpp-python==0.3.8
FROM python:3.12-slim-bookworm AS assets
WORKDIR /build
COPY backend/models.py .
RUN python models.py

FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libstdc++6 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false MALLOC_ARENA_MAX=2 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY backend/requirements.txt .
COPY --from=wheels /wheels/ /wheels/
RUN pip install --no-cache-dir -r requirements.txt /wheels/*.whl
COPY --from=assets /build/ml_models ./ml_models
COPY --from=web /ui/out ./public
COPY backend/app ./app
COPY backend/data ./data
USER 10001
EXPOSE 8000
CMD ["sh","-c","exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --limit-concurrency 25"]
