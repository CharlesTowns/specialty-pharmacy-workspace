# Build the integrated React UI; run the restricted, fictional FastAPI demo.
FROM node:24-bookworm-slim AS frontend-builder
WORKDIR /build
ENV VITE_DATA_SOURCE=http VITE_API_BASE_URL=/api/v1
COPY frontend/package.json frontend/package-lock.json ./frontend/
RUN cd frontend && npm ci
COPY B03/ ./B03/
COPY frontend/ ./frontend/
# Fail closed even for a manually initiated build if the AI UI is absent.
RUN test -f frontend/src/components/LibrarianPanel.tsx && \
    test -f frontend/src/services/librarianService.ts && \
    cd frontend && npm run build

FROM python:3.12-slim AS runtime
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY backend/requirements.txt ./backend/requirements.txt
RUN python -m pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ ./backend/
COPY B03/ ./B03/
COPY --from=frontend-builder /build/frontend/dist ./frontend/dist
USER 10001:10001
EXPOSE 10000
CMD ["sh", "-c", "exec uvicorn backend.render_demo_app:app --host 0.0.0.0 --port ${PORT:-10000} --workers 1"]
