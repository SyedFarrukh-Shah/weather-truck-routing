# One image: build the React app, then serve it from Django (WhiteNoise).
FROM node:22-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ backend/
COPY --from=frontend /app/frontend/dist frontend/dist
WORKDIR /app/backend
RUN DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput
CMD ["sh", "-c", "gunicorn config.wsgi --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 8 --timeout 120"]
