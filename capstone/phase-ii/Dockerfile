FROM node:22-bookworm-slim AS ui
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ backend/
COPY research/ research/
COPY --from=ui /app/frontend/dist frontend/dist
WORKDIR /app/backend
EXPOSE 8000
CMD ["python","-m","uvicorn","evacora.api:app","--host","0.0.0.0","--port","8000"]
