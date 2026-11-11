FROM node:24.22.2-bookworm-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM docker:28-cli AS docker-cli
FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/backend
ENV TIKTOKEN_CACHE_DIR=/app/tokenizer-cache
WORKDIR /app
COPY --from=docker-cli /usr/local/bin/docker /usr/local/bin/docker
COPY backend/requirements.lock.txt /app/backend/requirements.lock.txt
RUN pip install --no-cache-dir -r backend/requirements.lock.txt
COPY backend/ /app/backend/
RUN pip install --no-cache-dir --no-deps -e ./backend
COPY scripts/prepare_tokenizer.py /app/scripts/prepare_tokenizer.py
RUN python scripts/prepare_tokenizer.py
COPY scanner/ /app/scanner/
COPY evaluation/ /app/evaluation/
COPY demo/ /app/demo/
COPY scripts/smoke_api.py /app/scripts/smoke_api.py
COPY --from=ui /ui/dist /app/frontend/dist
RUN mkdir /scan-input /data /scanner-assets
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
