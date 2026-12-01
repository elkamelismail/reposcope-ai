FROM python:3.12-slim AS base
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY config/settings.yaml config/repositories.yaml ./config/
COPY collect/ ./collect/
COPY terraform/schemas/raw_entity.json ./terraform/schemas/raw_entity.json

FROM base AS ingestion
ENTRYPOINT ["python", "-m", "collect.pipeline"]

FROM base AS transformation
COPY transformation/requirements.txt ./transformation/requirements.txt
RUN pip install --no-cache-dir -r transformation/requirements.txt
COPY transformation/dbt/ ./transformation/dbt/
COPY scripts/run_dbt.py scripts/transform_pipeline.py ./scripts/
ENTRYPOINT ["python", "scripts/transform_pipeline.py"]

FROM base AS analyst
COPY agent/requirements.txt ./agent/requirements.txt
RUN pip install --no-cache-dir -r agent/requirements.txt
COPY agent/ ./agent/
COPY app/ ./app/
ENTRYPOINT ["python", "-m", "streamlit", "run", "app/main.py", "--server.address=0.0.0.0", "--server.port=8080", "--server.headless=true", "--browser.gatherUsageStats=false"]
