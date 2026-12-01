# Stage 1: Build React frontend
FROM node:22-alpine AS frontend-builder
WORKDIR /app/frontend/react-app

COPY frontend/react-app/package*.json ./
RUN npm ci

COPY frontend/react-app/ ./
RUN npm run build

# Stage 2: Run FastAPI backend + serve built frontend
FROM python:3.13-slim
WORKDIR /app/backend

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./
COPY --from=frontend-builder /app/frontend/react-app/dist /app/frontend/react-app/dist

EXPOSE 8000
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
